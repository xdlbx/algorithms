#include <stddef.h>
#include <stdint.h>

static uint64_t distance(int64_t high, int64_t low) {
    return (uint64_t)high - (uint64_t)low;
}

static int brackets(const int64_t *obs, size_t n, size_t k, int64_t q) {
    return obs[k] <= q && (k + 1 == n || q < obs[k + 1]);
}

static size_t predict(const int64_t *obs, size_t n, int64_t q, size_t *route) {
    if (n == 0 || q < obs[0]) {
        *route = 0;
        return n;
    }
    uint64_t slot = distance(q, obs[0]) / 3600;
    size_t k = slot < n ? (size_t)slot : n - 1;
    if (brackets(obs, n, k, q)) {
        *route = 1;
        return k;
    }
    if (obs[k] > q && k > 0 && brackets(obs, n, k - 1, q)) {
        *route = 2;
        return k - 1;
    }
    if (obs[k] <= q && k + 1 < n && brackets(obs, n, k + 1, q)) {
        *route = 2;
        return k + 1;
    }
    *route = 3;
    size_t lo = 0, hi = n;
    while (lo < hi) {
        size_t mid = lo + (hi - lo) / 2;
        if (obs[mid] <= q) lo = mid + 1;
        else hi = mid;
    }
    return lo - 1; /* q >= obs[0] */
}

/* Route counts are collected separately from timed calls. */
void clock_routes(const int64_t *obs, size_t n, const int64_t *q, size_t m, size_t *out) {
    for (size_t j = 0; j < m; j++) {
        size_t route;
        predict(obs, n, q[j], &route);
        out[route]++;
    }
}

void clock_point(const int64_t *obs, size_t n, const int64_t *q, size_t m,
                 uint64_t tol, int64_t *out) {
    for (size_t j = 0; j < m; j++) {
        size_t route;
        size_t k = predict(obs, n, q[j], &route);
        out[j] = k != n && distance(q[j], obs[k]) <= tol ? (int64_t)k : -1;
    }
}

void merge_point(const int64_t *obs, size_t n, const int64_t *q, size_t m,
                 uint64_t tol, int64_t *out) {
    size_t next = 0;
    for (size_t j = 0; j < m; j++) {
        while (next < n && obs[next] <= q[j]) next++;
        out[j] = next && distance(q[j], obs[next - 1]) <= tol ? (int64_t)(next - 1) : -1;
    }
}

/* Once the predecessor is known, all queries before the successor share it.
   Sorted queries can then be split at the inclusive tolerance boundary. */
static size_t emit(const int64_t *obs, size_t n, size_t k, const int64_t *q,
                   size_t m, size_t j, uint64_t tol, int64_t *out) {
    size_t next = k + 1;
    size_t end = j + 1;
    while (end < m && (next == n || q[end] < obs[next])) end++;
    while (j < end && distance(q[j], obs[k]) <= tol) out[j++] = (int64_t)k;
    while (j < end) out[j++] = -1;
    return end;
}

static size_t emit_unmatched(const int64_t *obs, size_t n, const int64_t *q,
                             size_t m, int64_t *out) {
    size_t j = 0;
    while (j < m && (n == 0 || q[j] < obs[0])) out[j++] = -1;
    return j;
}

void clock_group(const int64_t *obs, size_t n, const int64_t *q, size_t m,
                 uint64_t tol, int64_t *out) {
    size_t j = emit_unmatched(obs, n, q, m, out);
    while (j < m) {
        size_t route;
        size_t k = predict(obs, n, q[j], &route);
        j = emit(obs, n, k, q, m, j, tol, out);
    }
}

void merge_group(const int64_t *obs, size_t n, const int64_t *q, size_t m,
                 uint64_t tol, int64_t *out) {
    size_t j = emit_unmatched(obs, n, q, m, out);
    size_t next = 1;
    while (j < m) {
        while (next < n && obs[next] <= q[j]) next++;
        j = emit(obs, n, next - 1, q, m, j, tol, out);
    }
}
