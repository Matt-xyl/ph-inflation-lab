import unittest
from fractions import Fraction as F
from basket_case import read_levels, paired_levels, basket_gap


class BasketCaseTests(unittest.TestCase):
    def test_signed_november_gap(self):
        levels = paired_levels(read_levels(), "2026-11")
        def gap(food):
            return basket_gap(levels, (food, F(1,4), F(3,4)-food))
        self.assertAlmostEqual(float(gap(F(2,5))), .20266, places=5)
        self.assertAlmostEqual(float(gap(F(1,2))), -.46957, places=5)
        self.assertGreater(gap(F("0.429768")), 0)
        self.assertLess(gap(F("0.429769")), 0)

    def test_missing_prior_is_not_imputed(self):
        with self.assertRaises(KeyError):
            paired_levels(read_levels(), "2018-01")
    def test_invalid_weights_rejected(self):
        with self.assertRaises(ValueError):
            basket_gap([[1,1,1]]*4, (1,1,1))
