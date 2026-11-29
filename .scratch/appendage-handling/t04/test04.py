#!/usr/bin/env python3
"""Focused Ticket 04 regression tests for independently audited semantics."""
from collections import Counter
import unittest

import numpy as np
from scipy.spatial import cKDTree

import juglet1_wrap04 as wrap
import parse_crease04 as crease


class NearestQueryTests(unittest.TestCase):
    def test_query_order_is_indices_then_distances(self):
        tree = cKDTree(np.array([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]]))
        idx, dist = crease.query_nearest(tree, np.array([[2.0, 0.0, 0.0], [3.0, 0.0, 0.0]]))
        np.testing.assert_array_equal(idx, [1, 1])
        np.testing.assert_allclose(dist, [0.0, 1.0])


class AblationMaskTests(unittest.TestCase):
    def test_full_span_is_boolean_and_keeps_every_point(self):
        delta = np.array([-3.0, -0.1, 0.0, 2.5])
        mask = wrap.span_mask(delta, 360)
        self.assertEqual(mask.dtype, np.dtype(bool))
        np.testing.assert_array_equal(mask, np.ones(4, dtype=bool))
        narrow = wrap.span_mask(delta, 90)
        self.assertEqual(narrow.dtype, np.dtype(bool))
        np.testing.assert_array_equal(narrow, np.array([False, True, True, False]))

    def test_full_keeps_handle_and_nohandle_removes_it(self):
        keep = np.array([True, True, False, False])
        handle = np.array([True, False, True, False])
        np.testing.assert_array_equal(wrap.arm_mask(keep, handle, "FULL"), keep)
        np.testing.assert_array_equal(wrap.arm_mask(keep, handle, "NO_HANDLE"),
                                      np.array([False, True, False, False]))


class BridgedStageTests(unittest.TestCase):
    def test_empty_protrusion_band_maps_cleanly(self):
        empty = np.zeros(0, dtype=int)
        mask = np.zeros(0, dtype=bool)
        ids2, ids3, good = crease.mapped_band_ids(empty, empty, mask, mask)
        self.assertEqual(len(ids2), 0)
        self.assertEqual(len(ids3), 0)
        self.assertEqual(len(good), 0)
        self.assertEqual(crease.classify_band(ids2, ids3, Counter({0: 100, 1: 90}),
                                             Counter({0: 100, 1: 90}), 0,
                                             0, 0, 2, [[0], [1]])[0],
                         "split_clean")

    @staticmethod
    def stage(r2ids, r3ids, sizes2, sizes3, merges, tags3, mapped=None):
        r2ids = np.asarray(r2ids, dtype=int)
        r3ids = np.asarray(r3ids, dtype=int)
        band = max(len(r2ids), 1)
        mapped = len(r2ids) if mapped is None else mapped
        return crease.classify_band(r2ids, r3ids, sizes2, sizes3, merges,
                                    band, mapped, len(sizes2), tags3)[0]

    def test_band_already_in_r2_top_two_is_growth(self):
        self.assertEqual(self.stage([0, 0], [0, 0], Counter({0: 100, 1: 90}),
                                    Counter({0: 100, 1: 90}), 0, [[0], [1]]),
                         "growth_r2")

    def test_band_source_lineage_into_r3_top_two_is_merge(self):
        self.assertEqual(self.stage([2], [0], Counter({0: 100, 1: 90, 2: 10}),
                                    Counter({0: 110, 1: 90}), 1, [[0, 2], [1]]),
                         "merge_r3")

    def test_unrelated_merge_does_not_move_band(self):
        self.assertEqual(self.stage([2], [2], Counter({0: 100, 1: 90, 2: 10}),
                                    Counter({0: 100, 1: 90, 2: 10, 3: 15, 4: 15}),
                                    1, [[0], [1], [2], [3, 4]]),
                         "split_clean")

    def test_unmapped_band_is_shattered(self):
        self.assertEqual(self.stage([], [], Counter({0: 100, 1: 90}),
                                    Counter({0: 100, 1: 90}), 0, [[0], [1]], mapped=0),
                         "shattered")


if __name__ == "__main__":
    unittest.main()
