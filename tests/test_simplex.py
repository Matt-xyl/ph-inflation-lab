import unittest
from fractions import Fraction as F
from simplex_atlas import crossings,slice_roots,sign_numerator
from basket_case import read_levels,paired_levels,basket_gap

class AtlasTests(unittest.TestCase):
    def test_degeneracies(self):
        self.assertEqual(crossings((0,0,0)),("all",[]))
        self.assertEqual(crossings((0,0,3)),("none",[]))
        self.assertEqual(crossings((4,-4,1)),("isolated",[(F(1,2),F(1,2))]))
        self.assertEqual(crossings((1,-1,0)),("isolated",[(0,0),(1,1)]))
        k,rs=crossings((1,-1,F(2,9)))
        self.assertEqual(k,"isolated")
        for exact,(l,r) in zip((F(1,3),F(2,3)),rs,strict=True):
            self.assertLessEqual(l,exact);self.assertGreaterEqual(r,exact)
            self.assertLessEqual(r-l,F(1,10**8))
    def test_invalid_prior(self):
        with self.assertRaises(ValueError):
            sign_numerator(((1,)*3,(0,)*3,(1,)*3,(1,)*3),(1,0,0))
    def test_degenerate_slice(self):
        rows=((F(110),)*3,(F(100),)*3)*2
        self.assertEqual(slice_roots(rows,F(1,4)),("all",[]))
        self.assertEqual(slice_roots(rows,F(1)),("point-tie",[(0,0)]))
    def test_exact_sign_vs_direct_rates_at_each_vertex_and_reference_baskets(self):
        d=read_levels()
        levels=[paired_levels(d,m) for m in sorted({k[1] for k in d if k[1]>="2019"})]
        flips=0
        for rows in levels:
            for i in range(3):
                w=tuple(F(i==j) for j in range(3))
                n=sign_numerator(rows,w)
                direct=rows[0][i]/rows[1][i]-rows[2][i]/rows[3][i]
                self.assertEqual((n>0)-(n<0),(direct>0)-(direct<0))
            flips+=basket_gap(rows,(F(".4"),F(".25"),F(".35")))*basket_gap(rows,(F(".5"),F(".25"),F(".25")))<0
        self.assertEqual((flips,len(levels)),(10,95))
        k,((lo,hi),)=slice_roots(levels[-1],F(1,4))
        self.assertEqual(k,"isolated");self.assertTrue(F(".429768")<lo<=hi<F(".429769"))
        left=basket_gap(levels[-1],(lo,F(".25"),F(".75")-lo))
        right=basket_gap(levels[-1],(hi,F(".25"),F(".75")-hi))
        self.assertTrue(left>=0>=right)
