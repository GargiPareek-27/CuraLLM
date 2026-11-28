import unittest

from ml.evaluation.retrieval import agreement


class AgreementTests(unittest.TestCase):
    def test_perfect_agreement(self):
        labels = [0, 1, 2, 2, 1, 0]
        self.assertAlmostEqual(agreement.cohen_kappa(labels, labels), 1.0)
        self.assertEqual(agreement.percent_agreement(labels, labels), 1.0)

    def test_agreement_at_chance_level_is_zero(self):
        self.assertAlmostEqual(agreement.cohen_kappa([0, 0, 1, 1], [0, 1, 0, 1]), 0.0)

    def test_hand_computed_unweighted_kappa(self):
        first = [1, 1, 1, 0, 0, 0, 0, 0, 0, 0]
        second = [1, 1, 0, 0, 0, 0, 0, 0, 0, 1]
        # observed 0.8, expected 0.3*0.3 + 0.7*0.7 = 0.58, kappa = 0.22 / 0.42
        self.assertAlmostEqual(agreement.cohen_kappa(first, second), 0.22 / 0.42)

    def test_hand_computed_linear_weighted_kappa(self):
        # observed weighted 5/6, expected weighted 1/2, kappa = (5/6 - 1/2) / (1 - 1/2) = 2/3
        self.assertAlmostEqual(
            agreement.cohen_kappa([0, 1, 2], [0, 2, 2], labels=[0, 1, 2], weights="linear"), 2 / 3
        )

    def test_undefined_when_chance_agreement_is_certain(self):
        self.assertIsNone(agreement.cohen_kappa([1, 1, 1], [1, 1, 1], labels=[1]))

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            agreement.cohen_kappa([], [])
        with self.assertRaises(ValueError):
            agreement.cohen_kappa([1], [1, 2])
        with self.assertRaises(ValueError):
            agreement.cohen_kappa([1], [1], weights="quadratic")

    def test_confusion_matrix(self):
        table = agreement.confusion([0, 1, 1], [0, 1, 2], [0, 1, 2])
        self.assertEqual(table[1][1], 1)
        self.assertEqual(table[1][2], 1)
        self.assertEqual(table[0][0], 1)


if __name__ == "__main__":
    unittest.main()
