import random
import unittest
from collections import Counter
from itertools import combinations_with_replacement

from cadence_fold_counter import count


def physical(xs, w, c):
    cuts = sorted({0, w, *(x % w + 1 for x in xs)})
    return sum(end-p for p, end in zip(cuts, cuts[1:])
               if max(Counter((x-p)//w for x in xs).values(), default=0) <= c)


class CadenceTest(unittest.TestCase):
    def test_small_multisets(self):
        for n in range(7):
            for xs in combinations_with_replacement(range(7), n):
                for w in (1, 2, 3, 7, 9):
                    for c in (1, 2, 3, 5):
                        self.assertEqual(count(xs,w,c), physical(xs,w,c))

    def test_drawdowns_and_word_boundaries(self):
        rng = random.Random(134601)
        for _ in range(2000):
            w = rng.choice([3, 63, 64, 65, 4095, 4096, 4097, 2**63+3, 2**64-1])
            c = rng.randint(1,15)
            base = rng.choice([0, 2**63, 2**64-9999])
            xs = sorted(base+rng.randrange(9999) for _ in range(rng.randrange(40)))
            self.assertEqual(count(xs,w,c), physical(xs,w,c))
        self.assertEqual(count(range(1_000_000), 1, 1), 1)
        self.assertEqual(count([99]*1_000_000, 2**64-1, 3), 0)

    def test_invalid_parameters(self):
        for w, c in ((0,1),(-1,1),(2**64,1),(1,0)):
            with self.assertRaises(ValueError):
                count([],w,c)

    def test_full_exclusion_ends_the_excursion_stream(self):
        from cadence_fold_counter import _excursions
        self.assertEqual(list(_excursions([4, 4, 5], 9, 1)), [(4, 9)])


if __name__ == "__main__":
    unittest.main()
