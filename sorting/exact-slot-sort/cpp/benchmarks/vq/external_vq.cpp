#include <cstdint>
#include <vector>
#include "hwy/contrib/sort/vqsort.h"

void external_sort(std::vector<std::uint64_t>& keys) {
  hwy::VQSort(keys.data(), keys.size(), hwy::SortAscending());
}
