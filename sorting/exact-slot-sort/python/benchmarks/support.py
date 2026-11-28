"""Load the standalone implementations from the per-algorithm source tree."""
import importlib.util
from pathlib import Path

SORTING_ROOT = Path(__file__).resolve().parents[3]
# The historical IDs in raw timing CSVs are stable across the directory rename.
FOLDERS = {
    'dyadic-strict': 'exact-slot-sort',
    'dyadic-one-spill': 'one-spill-sort',
    'dyadic-pair-buckets': 'twin-bucket-sort',
    'spacing-pair-sort': 'any-spacing-pair-sort',
    'mean-width-pair-sort': 'mean-width-pair-sort'
}
SLUGS = tuple(FOLDERS)


def load(slug):
    path = SORTING_ROOT / FOLDERS[slug] / "python" / (FOLDERS[slug].replace("-", "_") + ".py")
    spec = importlib.util.spec_from_file_location(slug.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.sort_in_place
