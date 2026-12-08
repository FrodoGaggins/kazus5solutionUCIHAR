import unittest

import numpy as np

from preprocessing.split import chronological_group_split


class ChronologicalSplitTests(unittest.TestCase):
    def test_splits_are_disjoint_and_cover_all_rows(self):
        subjects = np.repeat([1, 2], 30)
        activities = np.tile(np.repeat([1, 2, 3], 10), 2)
        order = np.arange(len(subjects))
        train, validation, test, summary = chronological_group_split(
            subjects, activities, order
        )
        self.assertEqual(len(set(train) & set(validation)), 0)
        self.assertEqual(len(set(train) & set(test)), 0)
        self.assertEqual(len(set(validation) & set(test)), 0)
        self.assertEqual(len(train) + len(validation) + len(test), len(subjects))
        self.assertEqual(len(summary), 6)

    def test_temporal_order_is_preserved_within_each_group(self):
        subjects = np.ones(30, dtype=int)
        activities = np.repeat([1, 2, 3], 10)
        order = np.arange(30)
        train, validation, test, _ = chronological_group_split(
            subjects, activities, order
        )
        for activity_id in (1, 2, 3):
            group = np.flatnonzero(activities == activity_id)
            self.assertTrue(set(group[:7]).issubset(set(train)))
            self.assertTrue(set(group[7:8]).issubset(set(validation)))
            self.assertTrue(set(group[8:]).issubset(set(test)))


if __name__ == "__main__":
    unittest.main()
