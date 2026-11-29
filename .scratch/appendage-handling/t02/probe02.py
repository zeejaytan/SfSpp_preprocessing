#!/usr/bin/env python3
"""Ticket 02: probe the 21 meshes absent from the released cloud manifest."""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import multiprocessing as mp
import re
import struct
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

TARGETS = [
    "Pot_C_Piece_05", "Pot_C_Piece_06", "Pot_C_Piece_07",
    "Pot_D_Piece_30", "Pot_D_Piece_31", "Pot_D_Piece_32",
    "Pot_E_Piece_32", "Pot_E_Piece_33", "Pot_E_Piece_34",
    "Pot_F_Piece_07",
    "Pot_I_Piece_28", "Pot_I_Piece_29", "Pot_I_Piece_30",
    "Pot_J_Piece_12", "Pot_J_Piece_13", "Pot_J_Piece_14",
    "Pot_J_Piece_15", "Pot_J_Piece_16", "Pot_J_Piece_17",
    "Pot_J_Piece_18", "Pot_J_Piece_19",
]
DERIVED = {
    "Pot_F_Piece_07", "Pot_I_Piece_28", "Pot_I_Piece_29",
    "Pot_I_Piece_30", "Pot_J_Piece_12",
}
HEADER = [
    "stem", "vessel", "source", "mesh_verts", "bbox_diag_mm", "extents_mm",
    "cc_rc", "npts_cloud", "mesh_rc", "clusters_total", "c1_pts", "c2_pts",
    "c3_pts", "s0_pts", "s1_pts", "s1_over_s0", "mesh_covered_2mm_pct",
    "k_axes", "rank0_vs_auth_deg", "best_vs_auth_deg", "outcome",
]
PIPE_HEADER = [
    "stem", "source", "cc_rc", "mesh_rc", "mesh", "pcd", "log", "s0", "s1",
    "author_axis", "axis_source",
]
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_DL = None


def read_pipeline(run: Path) -> list[dict[str, str]]:
    with (run / "work/pipeline.tsv").open(newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        assert reader.fieldnames == PIPE_HEADER, reader.fieldnames
        rows = list(reader)
    rows.sort(key=lambda r: r["stem"])
    assert [r["stem"] for r in rows] == sorted(TARGETS)
    assert len(rows) == 21
    return rows


def read_obj_vertices(path: str | Path) -> np.ndarray:
    p = Path(path)
    if not p.is_file():
        return np.empty((0, 3), dtype=np.float64)
    vertices = []
    with p.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("v "):
                fields = line.split()
                if len(fields) >= 4:
                    vertices.append((float(fields[1]), float(fields[2]), float(fields[3])))
    if not vertices:
        return np.empty((0, 3), dtype=np.float64)
    return np.asarray(vertices, dtype=np.float64)


def _ply_layout(path: Path):
    elements = []
    fmt = None
    f = io.BytesIO(path.read_bytes())
    while True:
        raw = f.readline()
        if not raw:
            raise ValueError(f"truncated PLY header: {path}")
        line = raw.decode("ascii", errors="replace").strip()
        if line.startswith("format "):
            fmt = line.split()[1]
        elif line.startswith("element "):
            _, name, count = line.split()
            elements.append({"name": name, "count": int(count), "props": []})
        elif line.startswith("property ") and elements:
            parts = line.split()
            if parts[1] == "list":
                elements[-1]["props"].append(("list", parts[4], parts[2], parts[3]))
            else:
                elements[-1]["props"].append(("scalar", parts[2], parts[1]))
        elif line == "end_header":
            break
    return fmt, elements, f


def read_ply(path: str | Path) -> dict[str, np.ndarray]:
    p = Path(path)
    fmt, elements, f = _ply_layout(p)
    names = None
    scalar_types = {
        "char": "b", "int8": "b", "uchar": "B", "uint8": "B",
        "short": "h", "int16": "h", "ushort": "H", "uint16": "H",
        "int": "i", "int32": "i", "uint": "I", "uint32": "I",
        "float": "f", "float32": "f", "double": "d", "float64": "d",
    }
    endian = "<" if fmt == "binary_little_endian" else ">"
    if fmt == "ascii":
        tokens = f.read().split()
        cursor = 0
        for element in elements:
            rows = []
            for _ in range(element["count"]):
                values = {}
                for prop in element["props"]:
                    if prop[0] == "scalar":
                        values[prop[1]] = float(tokens[cursor])
                        cursor += 1
                    else:
                        count = int(tokens[cursor])
                        cursor += 1
                        cursor += count
                rows.append(values)
            if element["name"] == "vertex":
                names = rows
        assert names is not None, f"no vertex element in {p}"
        f.close()
        return {name: np.asarray([row[name] for row in names], dtype=np.float64) for name in names[0]}
    if fmt not in ("binary_little_endian", "binary_big_endian"):
        raise ValueError(f"unsupported PLY format {fmt!r}: {p}")

    def read_scalar(type_name):
        code = scalar_types[type_name]
        size = struct.calcsize(endian + code)
        raw = f.read(size)
        if len(raw) != size:
            raise ValueError(f"truncated binary PLY: {p}")
        return struct.unpack(endian + code, raw)[0]

    for element in elements:
        rows = []
        for _ in range(element["count"]):
            values = {}
            for prop in element["props"]:
                if prop[0] == "scalar":
                    values[prop[1]] = float(read_scalar(prop[2]))
                else:
                    count = int(read_scalar(prop[2]))
                    for _ in range(count):
                        read_scalar(prop[3])
            rows.append(values)
        if element["name"] == "vertex":
            names = rows
    assert names is not None, f"no vertex element in {p}"
    return {name: np.asarray([row[name] for row in names], dtype=np.float64) for name in names[0]}


def read_surface(path: str | Path) -> np.ndarray:
    """Return a 6 x N point+normal array."""
    p = Path(path)
    if not p.is_file() or p.stat().st_size == 0:
        return np.empty((6, 0), dtype=np.float64)
    with p.open("rb") as f:
        first = f.readline().strip()
    if first == b"ply":
        data = read_ply(p)
        for short, long in (("nx", "normal_x"), ("ny", "normal_y"), ("nz", "normal_z")):
            if long not in data and short in data:
                data[long] = data[short]
        for name in ("x", "y", "z", "normal_x", "normal_y", "normal_z"):
            if name not in data:
                raise ValueError(f"missing {name} in {p}")
        return np.vstack([data["x"], data["y"], data["z"],
                          data["normal_x"], data["normal_y"], data["normal_z"]]).astype(np.float64)
    data = np.loadtxt(p, dtype=np.float64, ndmin=2)
    if data.shape[0] == 6 and data.shape[1] != 6:
        data = data.T
    if data.shape[1] < 6:
        raise ValueError(f"surface has {data.shape[1]} columns, expected at least 6: {p}")
    return np.ascontiguousarray(data[:, :6].T, dtype=np.float64)


def read_author_axis(path: str | Path) -> np.ndarray | None:
    p = Path(path)
    if not p.is_file() or p.stat().st_size == 0:
        return None
    rows = np.loadtxt(p, dtype=np.float64, ndmin=2)
    if rows.shape[1] != 6:
        raise ValueError(f"author axis must have six columns: {p}: {rows.shape}")
    axes = np.vstack([rows[:, 3:6].T, rows[:, 0:3].T])
    good = []
    for j in range(axes.shape[1]):
        norm = np.linalg.norm(axes[:3, j])
        if norm > 0 and np.isfinite(norm):
            axes[:3, j] /= norm
            good.append(j)
    if not good:
        return None
    return np.ascontiguousarray(axes[:, good])


def line_angle_deg(u: np.ndarray, v: np.ndarray) -> float:
    nu, nv = np.linalg.norm(u), np.linalg.norm(v)
    if nu == 0 or nv == 0:
        return -1.0
    cosine = float(np.clip(abs(np.dot(u / nu, v / nv)), 0.0, 1.0))
    return math.degrees(math.acos(cosine))


def parse_mesh_log(path: str | Path) -> tuple[int, int, int, int, int]:
    p = Path(path)
    if not p.is_file():
        return -1, -1, -1, -1, -1
    text = ANSI.sub("", p.read_text(encoding="utf-8", errors="replace"))
    totals = re.findall(r"Total points:\s*(\d+)", text)
    npts = int(totals[0]) if totals else -1
    blocks = re.findall(
        r"Number of clusters is equal to\s+(\d+)(.*?)Points in two clusters",
        text, flags=re.S,
    )
    if not blocks:
        return npts, -1, -1, -1, -1
    total_text, body = blocks[-1]
    counts = {int(k): int(v) for k, v in re.findall(r"Cluster\s+(\d+)\s*:\s*(\d+)", body)}
    return npts, int(total_text), counts.get(1, -1), counts.get(2, -1), counts.get(3, -1)


def frozen_axis_lib():
    global _DL
    if _DL is None:
        import t03_lib as dl
        _DL = dl
    return _DL


def extract_axes(c0: np.ndarray, c1: np.ndarray):
    dl = frozen_axis_lib()
    cloud = np.ascontiguousarray(np.hstack([c0, c1]), dtype=np.float64)
    out = dl.draw_pool(cloud, seeds=10, step=10)
    reps, sizes, vectors = out[0], out[1], out[2]
    vectors = np.asarray(vectors, dtype=np.float64)
    if vectors.size == 0 or vectors.ndim != 2 or vectors.shape[1] == 0:
        return np.empty((6, 0), dtype=np.float64), []
    selector = getattr(dl, "select_union_lines", None)
    if selector is None:
        from sfs_axes.select import select_union_lines as selector
    axes, costs = selector(reps, sizes, c0, c1, cloud, 6, tri_select=None)
    axes = np.asarray(axes, dtype=np.float64)
    if axes.size == 0:
        return np.empty((6, 0), dtype=np.float64), []
    if axes.shape[0] != 6:
        raise ValueError(f"selector returned shape {axes.shape}, expected 6 x K")
    for j in range(axes.shape[1]):
        norm = np.linalg.norm(axes[:3, j])
        if norm > 0:
            axes[:3, j] /= norm
    return np.ascontiguousarray(axes), np.asarray(costs, dtype=np.float64).ravel().tolist()


def process_piece(run_string: str, row: dict[str, str]) -> dict:
    run = Path(run_string)
    stem = row["stem"]
    started = time.monotonic()
    mesh = read_obj_vertices(row["mesh"])
    wall_errors = {}
    walls = {}
    for key in ("s0", "s1"):
        try:
            walls[key] = read_surface(row[key])
        except Exception as exc:
            walls[key] = np.empty((6, 0), dtype=np.float64)
            wall_errors[key] = f"{type(exc).__name__}: {exc}"
    c0, c1 = walls["s0"], walls["s1"]
    mesh_verts = int(len(mesh))
    if mesh_verts:
        lo, hi = mesh.min(axis=0), mesh.max(axis=0)
        bbox_diag = float(np.linalg.norm(hi - lo))
        centered = mesh - mesh.mean(axis=0)
        _, _, vt = np.linalg.svd(centered, full_matrices=False)
        projected = centered @ vt[:3].T
        extents = np.sort(np.ptp(projected, axis=0))[::-1]
        extents_text = "x".join(f"{float(v):.1f}" for v in extents)
    else:
        bbox_diag, extents_text = -1.0, "-1.0x-1.0x-1.0"
    wall_positions = np.vstack([c0[:3].T, c1[:3].T]) if c0.shape[1] + c1.shape[1] else np.empty((0, 3))
    if mesh_verts and len(wall_positions):
        distances = cKDTree(wall_positions).query(mesh, k=1)[0]
        covered_pct = float(100.0 * np.mean(distances <= 2.0))
    else:
        covered_pct = -1.0
    npts, clusters, c1_pts, c2_pts, c3_pts = parse_mesh_log(row["log"])
    cc_rc, mesh_rc = int(row["cc_rc"]), int(row["mesh_rc"])
    s0_pts, s1_pts = int(c0.shape[1]), int(c1.shape[1])
    s1_over_s0 = 0.0 if s0_pts == 0 else float(s1_pts / s0_pts)
    author = read_author_axis(row["author_axis"])
    author_is_dummy = row["axis_source"] == "dummy_C07"
    axes = np.empty((6, 0), dtype=np.float64)
    costs = []
    axis_error = None
    if cc_rc == 0 and mesh_rc == 0 and s0_pts > 0 and s1_pts > 0:
        try:
            axes, costs = extract_axes(c0, c1)
        except Exception as exc:
            axis_error = f"{type(exc).__name__}: {exc}"
    k_axes = int(axes.shape[1])
    if k_axes:
        axis_dir = run / "out/axes"
        axis_dir.mkdir(parents=True, exist_ok=True)
        with (axis_dir / f"{stem}_Axis.xyz").open("w") as f:
            for j in range(k_axes):
                f.write(" ".join(f"{v:.9f}" for v in axes[3:6, j]))
                f.write(" ")
                f.write(" ".join(f"{v:.9f}" for v in axes[:3, j]))
                f.write("\n")
    rank0_angle = best_angle = -1.0
    if k_axes and author is not None and not author_is_dummy:
        rank0_angle = min(line_angle_deg(axes[:3, 0], author[:3, j]) for j in range(author.shape[1]))
        best_angle = min(
            line_angle_deg(axes[:3, i], author[:3, j])
            for i in range(min(3, k_axes)) for j in range(author.shape[1])
        )
    if cc_rc != 0:
        outcome = "cc_failed"
    elif mesh_rc != 0 or s0_pts == 0 or s1_pts == 0:
        outcome = "mesh_failed"
    elif k_axes == 0:
        outcome = "walls_only"
    else:
        outcome = "walls_and_axes"
    return {
        "stem": stem,
        "vessel": stem.split("_Piece_")[0],
        "source": row["source"],
        "mesh_verts": mesh_verts,
        "bbox_diag_mm": bbox_diag,
        "extents_mm": extents_text,
        "cc_rc": cc_rc,
        "npts_cloud": npts,
        "mesh_rc": mesh_rc,
        "clusters_total": clusters,
        "c1_pts": c1_pts,
        "c2_pts": c2_pts,
        "c3_pts": c3_pts,
        "s0_pts": s0_pts,
        "s1_pts": s1_pts,
        "s1_over_s0": s1_over_s0,
        "mesh_covered_2mm_pct": covered_pct,
        "k_axes": k_axes,
        "rank0_vs_auth_deg": rank0_angle,
        "best_vs_auth_deg": best_angle,
        "outcome": outcome,
        "author_axis_count": 0 if author_is_dummy or author is None else int(author.shape[1]),
        "axis_costs": costs,
        "axis_error": axis_error,
        "wall_errors": wall_errors,
        "axis_seconds": time.monotonic() - started,
    }


def fmt_number(value, digits=6):
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    return f"{float(value):.{digits}f}"


def write_results(run: Path, results: list[dict]) -> None:
    with (run / "evidence/excluded_21_probe.tsv").open("w", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(HEADER)
        for r in results:
            writer.writerow([
                r["stem"], r["vessel"], r["source"], r["mesh_verts"],
                fmt_number(r["bbox_diag_mm"], 4), r["extents_mm"], r["cc_rc"],
                r["npts_cloud"], r["mesh_rc"], r["clusters_total"], r["c1_pts"],
                r["c2_pts"], r["c3_pts"], r["s0_pts"], r["s1_pts"],
                fmt_number(r["s1_over_s0"]), fmt_number(r["mesh_covered_2mm_pct"], 4),
                r["k_axes"], fmt_number(r["rank0_vs_auth_deg"], 4),
                fmt_number(r["best_vs_auth_deg"], 4), r["outcome"],
            ])
    audit = []
    for r in results:
        item = {k: v for k, v in r.items() if k not in HEADER}
        item["stem"] = r["stem"]
        audit.append(item)
    (run / "evidence/axis_metrics.json").write_text(json.dumps(audit, indent=2) + "\n")
    manifest = [
        "name\tpath\tdescription",
        "Excluded_21_meshes_and_walls_gallery.png\trenders/Excluded_21_meshes_and_walls_gallery.png\tAll 21 excluded meshes with S0/S1, rank-0 axes, and 3D/XY views",
        "Pot_J_excluded_13_to_19_detail.png\trenders/Pot_J_excluded_13_to_19_detail.png\tPot J pieces 13-19 with mesh, S0/S1, estimated rank-0 and author axes in 3D/XY/XZ",
    ]
    (run / "evidence/renders.tsv").write_text("\n".join(manifest) + "\n")


def thin(points: np.ndarray, limit: int = 6000) -> np.ndarray:
    if len(points) <= limit:
        return points
    idx = np.linspace(0, len(points) - 1, limit, dtype=int)
    return points[idx]


def surface_positions(path: str) -> np.ndarray:
    try:
        return read_surface(path)[:3].T
    except Exception:
        return np.empty((0, 3), dtype=np.float64)


def load_render_data(row: dict[str, str]) -> dict:
    return {
        "mesh": read_obj_vertices(row["mesh"]),
        "s0": surface_positions(row["s0"]),
        "s1": surface_positions(row["s1"]),
        "author": read_author_axis(row["author_axis"]),
        "author_is_dummy": row["axis_source"] == "dummy_C07",
    }


def axis_segment(axis_column: np.ndarray, center: np.ndarray, span: float) -> tuple[np.ndarray, np.ndarray]:
    direction = axis_column[:3]
    norm = np.linalg.norm(direction)
    if norm == 0:
        direction = np.array([0.0, 0.0, 1.0])
    else:
        direction = direction / norm
    point = axis_column[3:6]
    foot = point + direction * float(np.dot(center - point, direction))
    return foot - direction * span / 2.0, foot + direction * span / 2.0


def geometry_bounds(data: dict, extra_axes: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    arrays = [a for a in (data["mesh"], data["s0"], data["s1"]) if len(a)]
    if arrays:
        points = np.vstack(arrays)
    else:
        points = np.empty((0, 3))
    if len(points):
        lo, hi = points.min(axis=0), points.max(axis=0)
    else:
        lo, hi = np.array([-1.0, -1.0, -1.0]), np.array([1.0, 1.0, 1.0])
    span = max(float(np.linalg.norm(hi - lo)), 30.0)
    center = (lo + hi) / 2.0
    for axis in extra_axes:
        if axis is not None and axis.shape[1]:
            for j in range(axis.shape[1]):
                p0, p1 = axis_segment(axis[:, j], center, span * 1.4)
                lo = np.minimum(lo, np.minimum(p0, p1))
                hi = np.maximum(hi, np.maximum(p0, p1))
    pad = np.maximum((hi - lo) * 0.06, 1.0)
    return lo - pad, hi + pad


def add_scale_bar_2d(ax, lo, hi, dims=(0, 1)):
    x0, x1 = sorted((float(lo[dims[0]]), float(hi[dims[0]])))
    y0, y1 = sorted((float(lo[dims[1]]), float(hi[dims[1]])))
    xr, yr = x1 - x0, y1 - y0
    sx, sy = x0 + 0.06 * xr, y0 + 0.07 * yr
    ax.plot([sx, sx + 20.0], [sy, sy], color="black", lw=1.6, solid_capstyle="butt")
    ax.plot([sx, sx], [sy - 0.015 * yr, sy + 0.015 * yr], color="black", lw=1.2)
    ax.plot([sx + 20.0, sx + 20.0], [sy - 0.015 * yr, sy + 0.015 * yr], color="black", lw=1.2)
    ax.text(sx + 10.0, sy + 0.035 * yr, "20 mm", ha="center", va="bottom", fontsize=7)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal", adjustable="box")


def add_scale_bar_3d(ax, lo, hi):
    x0, x1 = float(lo[0]), float(hi[0])
    y0, z0 = float(lo[1]), float(hi[1])
    sx = x0 + 0.06 * (x1 - x0)
    ax.plot([sx, sx + 20.0], [y0, y0], [z0, z0], color="black", lw=1.8)
    ax.text(sx + 10.0, y0, z0, "20 mm", color="black", fontsize=7, ha="center")


def plot_piece(ax, data: dict, estimated: np.ndarray, view: str, show_author: bool):
    extra = []
    if estimated is not None and estimated.shape[1]:
        extra.append(estimated[:, :1])
    if show_author and data["author"] is not None and not data["author_is_dummy"]:
        extra.append(data["author"])
    lo, hi = geometry_bounds(data, extra)
    center = (lo + hi) / 2.0
    span = max(float(np.linalg.norm(hi - lo)), 30.0)
    if view == "3D":
        for key, color, size, alpha in (
            ("mesh", "0.72", 2.0, 0.28),
            ("s0", "#2166ac", 3.0, 0.95),
            ("s1", "#e66101", 3.0, 0.95),
        ):
            points = thin(data[key])
            if len(points):
                ax.scatter(points[:, 0], points[:, 1], points[:, 2],
                           c=color, s=size, alpha=alpha, linewidths=0, rasterized=True)
        if estimated is not None and estimated.shape[1]:
            p0, p1 = axis_segment(estimated[:, 0], center, span * 1.35)
            ax.plot([p0[0], p1[0]], [p0[1], p1[1]], [p0[2], p1[2]],
                    color="#1b9e77", lw=2.0, label="estimated rank-0")
        if show_author and data["author"] is not None and not data["author_is_dummy"]:
            for j in range(data["author"].shape[1]):
                p0, p1 = axis_segment(data["author"][:, j], center, span * 1.25)
                ax.plot([p0[0], p1[0]], [p0[1], p1[1]], [p0[2], p1[2]],
                        color="#984ea3", lw=1.2, ls="--", alpha=0.9)
        ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
        ax.set_box_aspect(np.maximum(hi - lo, 1e-6))
        ax.view_init(elev=24, azim=-58)
        ax.set_xlabel("X (mm)", fontsize=7); ax.set_ylabel("Y (mm)", fontsize=7); ax.set_zlabel("Z (mm)", fontsize=7)
        ax.tick_params(labelsize=6)
        add_scale_bar_3d(ax, lo, hi)
    else:
        dims = (0, 1) if view == "XY" else (0, 2)
        for key, color, size, alpha in (
            ("mesh", "0.72", 2.0, 0.28),
            ("s0", "#2166ac", 3.0, 0.95),
            ("s1", "#e66101", 3.0, 0.95),
        ):
            points = thin(data[key])
            if len(points):
                ax.scatter(points[:, dims[0]], points[:, dims[1]],
                           c=color, s=size, alpha=alpha, linewidths=0, rasterized=True)
        if estimated is not None and estimated.shape[1]:
            p0, p1 = axis_segment(estimated[:, 0], center, span * 1.35)
            ax.plot([p0[dims[0]], p1[dims[0]]], [p0[dims[1]], p1[dims[1]]],
                    color="#1b9e77", lw=2.0)
        if show_author and data["author"] is not None and not data["author_is_dummy"]:
            for j in range(data["author"].shape[1]):
                p0, p1 = axis_segment(data["author"][:, j], center, span * 1.25)
                ax.plot([p0[dims[0]], p1[dims[0]]], [p0[dims[1]], p1[dims[1]]],
                        color="#984ea3", lw=1.2, ls="--", alpha=0.9)
        add_scale_bar_2d(ax, lo, hi, dims)
        ax.set_xlabel(f"{'XY'[0]} (mm)", fontsize=7)
        ax.set_ylabel(f"{'XY'[1] if view == 'XY' else 'Z'} (mm)", fontsize=7)
        ax.tick_params(labelsize=6)
    if not any(len(data[k]) for k in ("mesh", "s0", "s1")):
        ax.text(0.5, 0.5, "no geometry", transform=ax.transAxes, ha="center", va="center")


def render(run: Path, rows: list[dict[str, str]], results: list[dict]) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    by_stem = {r["stem"]: r for r in results}
    data_by_stem = {r["stem"]: load_render_data(r) for r in rows}
    estimated_by_stem = {}
    for stem in TARGETS:
        path = run / "out/axes" / f"{stem}_Axis.xyz"
        if path.is_file():
            estimated_by_stem[stem] = read_author_axis(path)
        else:
            estimated_by_stem[stem] = np.empty((6, 0), dtype=np.float64)

    fig = plt.figure(figsize=(18, 42), dpi=180)
    for i, stem in enumerate(TARGETS):
        r = by_stem[stem]
        row, pair = divmod(i, 3)
        col = pair * 2
        ax3 = fig.add_subplot(7, 6, row * 6 + col + 1, projection="3d")
        ax2 = fig.add_subplot(7, 6, row * 6 + col + 2)
        plot_piece(ax3, data_by_stem[stem], estimated_by_stem[stem], "3D", False)
        plot_piece(ax2, data_by_stem[stem], estimated_by_stem[stem], "XY", False)
        title = (f"{stem}\next {r['extents_mm']} mm | S0 {r['s0_pts']} | S1 {r['s1_pts']} | "
                 f"k={r['k_axes']} | {r['outcome']}")
        ax3.set_title(title, fontsize=8, pad=4)
        ax2.set_title("XY", fontsize=8, pad=4)
    fig.suptitle("Ticket 02 — 21 author-excluded special-part meshes (gray mesh, blue S0, orange S1, green rank-0 axis)", fontsize=14)
    fig.tight_layout(rect=(0, 0, 1, 0.997), pad=0.7, h_pad=1.0, w_pad=0.5)
    gallery = run / "renders/Excluded_21_meshes_and_walls_gallery.png"
    fig.savefig(gallery, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    detail_stems = [f"Pot_J_Piece_{n:02d}" for n in range(13, 20)]
    fig = plt.figure(figsize=(15, 35), dpi=180)
    for i, stem in enumerate(detail_stems):
        r = by_stem[stem]
        for j, view in enumerate(("3D", "XY", "XZ")):
            ax = fig.add_subplot(7, 3, i * 3 + j + 1, projection="3d" if view == "3D" else None)
            plot_piece(ax, data_by_stem[stem], estimated_by_stem[stem], view, True)
            ax.set_title(f"{stem} — {view}\next {r['extents_mm']} | S0 {r['s0_pts']} | S1 {r['s1_pts']} | k={r['k_axes']} | {r['outcome']}", fontsize=8, pad=4)
    fig.suptitle("Pot J excluded pieces 13–19 — gray mesh, blue S0, orange S1, green estimated rank-0, purple dashed author axes", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.997), pad=0.8, h_pad=1.2, w_pad=0.6)
    detail = run / "renders/Pot_J_excluded_13_to_19_detail.png"
    fig.savefig(detail, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def verify(run: Path) -> dict:
    tsv = run / "evidence/excluded_21_probe.tsv"
    lines = tsv.read_text().splitlines()
    assert len(lines) == 22, f"probe TSV has {len(lines)} lines"
    with tsv.open(newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        assert reader.fieldnames == HEADER, reader.fieldnames
        rows = list(reader)
    assert [r["stem"] for r in rows] == TARGETS
    numeric = [3, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19]
    for r in rows:
        assert len(r) == 21
        for index in numeric:
            value = float(r[HEADER[index]])
            assert math.isfinite(value), (r["stem"], HEADER[index], value)
        extents = [float(x) for x in r["extents_mm"].split("x")]
        assert len(extents) == 3 and all(math.isfinite(x) for x in extents)
        assert extents == sorted(extents, reverse=True) or all(x == -1.0 for x in extents)
        assert r["vessel"] == r["stem"].split("_Piece_")[0]
        expected_source = "t09_derived" if r["stem"] in DERIVED else "fresh_probe"
        assert r["source"] == expected_source
        s0, s1 = int(r["s0_pts"]), int(r["s1_pts"])
        ratio = float(r["s1_over_s0"])
        expected_ratio = 0.0 if s0 == 0 else s1 / s0
        assert abs(ratio - expected_ratio) < 1e-5
        coverage = float(r["mesh_covered_2mm_pct"])
        assert coverage == -1.0 or 0.0 <= coverage <= 100.0
        k = int(r["k_axes"])
        if int(r["cc_rc"]) != 0:
            outcome = "cc_failed"
        elif int(r["mesh_rc"]) != 0 or s0 == 0 or s1 == 0:
            outcome = "mesh_failed"
        elif k == 0:
            outcome = "walls_only"
        else:
            outcome = "walls_and_axes"
        assert r["outcome"] == outcome
        if k == 0 or r["stem"] == "Pot_C_Piece_07":
            assert float(r["rank0_vs_auth_deg"]) == -1.0
            assert float(r["best_vs_auth_deg"]) == -1.0
    renders = (run / "evidence/renders.tsv").read_text().splitlines()
    assert len(renders) == 3
    assert renders[0] == "name\tpath\tdescription"
    expected_names = [
        "Excluded_21_meshes_and_walls_gallery.png",
        "Pot_J_excluded_13_to_19_detail.png",
    ]
    assert [line.split("\t")[0] for line in renders[1:]] == expected_names
    from PIL import Image
    for name in expected_names:
        path = run / "renders" / name
        assert path.stat().st_size > 20 * 1024, (name, path.stat().st_size)
        with Image.open(path) as image:
            image.load()
            dpi = image.info.get("dpi", (0.0, 0.0))
            assert min(float(x) for x in dpi) >= 150.0, (name, dpi)
            assert image.format == "PNG"
    authority = run / "evidence/corpus_authority.txt"
    assert authority.is_file() and authority.stat().st_size > 0
    assert (run / "evidence/axis_metrics.json").is_file()
    status_path = run / "logs/run_status.txt"
    if status_path.exists():
        status_lines = status_path.read_text().splitlines()
        assert len(status_lines) == 1, status_lines
        fields = status_lines[0].strip("|").split("|")
        assert len(fields) == 7, fields
        assert fields[2] == "sapphire", fields
        assert fields[3] == "8", fields
        assert fields[4] == "COMPLETED", fields
        assert fields[5] == "0:0", fields
    return {
        "rows": len(rows),
        "columns": len(HEADER),
        "outcomes": {name: sum(r["outcome"] == name for r in rows)
                     for name in ("cc_failed", "mesh_failed", "walls_only", "walls_and_axes")},
        "renders": expected_names,
        "run_status_checked": status_path.exists(),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    run = args.run.resolve()
    if args.verify_only:
        print(json.dumps(verify(run), sort_keys=True))
        return
    rows = read_pipeline(run)
    results = []
    context = mp.get_context("fork")
    with ProcessPoolExecutor(max_workers=max(1, min(args.jobs, 8)), mp_context=context) as pool:
        for result in pool.map(process_piece, [str(run)] * len(rows), rows):
            results.append(result)
            print(f"PROBE_DONE {result['stem']} {result['outcome']} k={result['k_axes']} "
                  f"S0={result['s0_pts']} S1={result['s1_pts']}", flush=True)
    results.sort(key=lambda r: r["stem"])
    write_results(run, results)
    render(run, rows, results)
    print(json.dumps(verify(run), sort_keys=True))


if __name__ == "__main__":
    main()
