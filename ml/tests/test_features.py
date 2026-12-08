import unittest

import numpy as np

from preprocessing.features import FEATURE_NAMES, extract_features


class FeatureExtractionTests(unittest.TestCase):
    def test_feature_dimension(self):
        window = np.zeros((128, 6), dtype=np.float32)
        features = extract_features(window)
        self.assertEqual(features.shape, (1, 56))
        self.assertEqual(len(FEATURE_NAMES), 56)

    def test_batch_feature_dimension(self):
        windows = np.zeros((4, 128, 6), dtype=np.float32)
        features = extract_features(windows)
        self.assertEqual(features.shape, (4, 56))

    def test_invalid_window_shape_fails(self):
        with self.assertRaises(ValueError):
            extract_features(np.zeros((100, 6), dtype=np.float32))

    def test_non_finite_data_fails(self):
        window = np.zeros((128, 6), dtype=np.float32)
        window[0, 0] = np.nan
        with self.assertRaises(ValueError):
            extract_features(window)


if __name__ == "__main__":
    unittest.main()
