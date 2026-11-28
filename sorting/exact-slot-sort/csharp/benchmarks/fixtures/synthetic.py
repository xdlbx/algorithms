"""Study-defined mechanism checks. All arithmetic in the PRNG wraps at 64 bits."""
from common import key_files, key_record, save_words, slot_route

MASK = (1 << 64) - 1
N = 65_536


class SplitMix64:
    def __init__(self, seed):
        self.state = seed

    def word(self):
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        return z ^ (z >> 31)

    def shuffle(self, values):
        for i in range(len(values) - 1, 0, -1):
            size = i + 1
            threshold = (1 << 64) % size
            x = self.word()
            while x < threshold:
                x = self.word()
            j = x % size
            values[i], values[j] = values[j], values[i]


def generate(out):
    records = []
    for seed, stage in [(1729, "discovery"), (65537, "confirmation")]:
        for family in ["aligned-jitter", "late-duplicate", "full-u64", "exact-progression"]:
            rng = SplitMix64(seed)
            if family in ("aligned-jitter", "late-duplicate"):
                base = 1 << 63
                keys = [base + 64*i + (rng.word() & 63) for i in range(N)]
                keys[0], keys[-1] = base, base + N*64 - 1
                if family == "late-duplicate":
                    duplicate = keys[N//3]
                    del keys[N//2]
                    rng.shuffle(keys)
                    keys.append(duplicate)
                else:
                    rng.shuffle(keys)
            elif family == "full-u64":
                keys = [rng.word() for _ in range(N)]
            else:
                keys = [(1 << 63) + i for i in range(N)]
                rng.shuffle(keys)
            ident = f"study-{family}-{seed}"
            raw, expected = key_files(out, ident)
            save_words(raw, keys)
            save_words(expected, sorted(keys))
            route, pos = slot_route(keys)
            if family == "late-duplicate" and (route, pos) != ("collision_fallback", N - 1):
                raise AssertionError("collision should be on the last insertion")
            if family in ("aligned-jitter", "exact-progression") and route != "placed":
                raise AssertionError("one key per slot required")
            records.append(key_record(out, ident, "synthetic", stage, N, "timing", route))
    return records
