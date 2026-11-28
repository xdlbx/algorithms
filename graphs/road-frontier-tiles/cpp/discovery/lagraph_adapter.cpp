#include "lagraph_adapter.hpp"
#include <LAGraph.h>
#include <algorithm>
#include <limits>
#include <stdexcept>
#include <string>

namespace {
void check(int code, const char* where, const char* detail = "") {
    if (code != GrB_SUCCESS)
        throw std::runtime_error(std::string(where) + " returned " + std::to_string(code) + " " + detail);
}
struct Runtime {
    int threads = 0;
    Runtime() {
        char msg[LAGRAPH_MSG_LEN]{};
        check(LAGraph_Init(msg), "LAGraph_Init", msg);
        int outer = 0;
        check(LAGraph_GetNumThreads(&outer, &threads, msg), "get default threads", msg);
    }
    ~Runtime() { LAGraph_Finalize(nullptr); }
};
Runtime& runtime() {
    static Runtime session;
    return session;
}
struct BuildObjects {
    GrB_Matrix adjacency = nullptr;
    GrB_Scalar one = nullptr;
    ~BuildObjects() {
        GrB_Matrix_free(&adjacency);
        GrB_Scalar_free(&one);
    }
};
struct Levels {
    GrB_Vector vector = nullptr;
    int8_t* bitmap = nullptr;
    void* data = nullptr;
    ~Levels() {
        GrB_Vector_free(&vector);
        LAGraph_Free(reinterpret_cast<void**>(&bitmap), nullptr);
        LAGraph_Free(&data, nullptr);
    }
};
}

struct LAGraphDistances::State {
    LAGraph_Graph graph = nullptr;
    size_t n = 0;
    uint64_t storage = 0;
    uint64_t extract_bytes = 0;
    ~State() { LAGraph_Delete(&graph, nullptr); }
};

LAGraphDistances::LAGraphDistances(const std::vector<uint32_t>& offsets,
                                   const std::vector<uint32_t>& neighbors)
    : state_(std::make_unique<State>()) {
    runtime();
    if (offsets.empty() || offsets.front() != 0 || offsets.back() != neighbors.size() ||
        !std::is_sorted(offsets.begin(), offsets.end()) ||
        offsets.size() - 1 > static_cast<size_t>(std::numeric_limits<int32_t>::max()))
        throw std::invalid_argument("invalid CSR shape");
    state_->n = offsets.size() - 1;
    std::vector<GrB_Index> row(neighbors.size()), col(neighbors.begin(), neighbors.end());
    for (size_t i = 0; i < state_->n; ++i)
        std::fill(row.begin() + offsets[i], row.begin() + offsets[i+1], i);
    if (std::any_of(col.begin(), col.end(), [this](GrB_Index j){ return j >= state_->n; }))
        throw std::invalid_argument("invalid neighbor");
    BuildObjects b;
    check(GrB_Matrix_new(&b.adjacency, GrB_BOOL, state_->n, state_->n), "new adjacency");
    check(GrB_Matrix_set_INT32(b.adjacency, GrB_ROWMAJOR, GrB_STORAGE_ORIENTATION_HINT), "adjacency row order");
    check(GrB_Scalar_new(&b.one, GrB_BOOL), "new Boolean one");
    check(GrB_Scalar_setElement_BOOL(b.one, true), "set Boolean one");
    if (!row.empty())
        check(GxB_Matrix_build_Scalar(b.adjacency, row.data(), col.data(), b.one, row.size()), "build adjacency");
    check(GrB_Matrix_wait(b.adjacency, GrB_MATERIALIZE), "materialize adjacency");
    char msg[LAGRAPH_MSG_LEN]{};
    check(LAGraph_New(&state_->graph, &b.adjacency, LAGraph_ADJACENCY_UNDIRECTED, msg), "new undirected graph", msg);
    check(LAGraph_Cached_OutDegree(state_->graph, msg), "cache out-degree", msg);
    check(GrB_Vector_wait(state_->graph->out_degree, GrB_MATERIALIZE), "materialize out-degree");
    size_t adjacency_bytes = 0, degree_bytes = 0;
    check(GxB_Matrix_memoryUsage(&adjacency_bytes, state_->graph->A), "adjacency bytes");
    check(GxB_Vector_memoryUsage(&degree_bytes, state_->graph->out_degree), "degree bytes");
    state_->storage = sizeof(*state_->graph) + adjacency_bytes + degree_bytes;
}

LAGraphDistances::~LAGraphDistances() = default;
int LAGraphDistances::default_threads() const { return runtime().threads; }
void LAGraphDistances::set_threads(int n) {
    if (n < 1) throw std::invalid_argument("thread count must be positive");
    char msg[LAGRAPH_MSG_LEN]{};
    check(LAGraph_SetNumThreads(1, n, msg), "LAGraph_SetNumThreads", msg);
    int outer = 0, inner = 0;
    check(LAGraph_GetNumThreads(&outer, &inner, msg), "LAGraph_GetNumThreads", msg);
    if (outer != 1 || inner != n) throw std::runtime_error("thread configuration did not take effect");
}
uint64_t LAGraphDistances::graph_bytes() const { return state_->storage; }
uint64_t LAGraphDistances::last_workspace_bytes() const { return state_->extract_bytes; }

std::vector<int32_t> LAGraphDistances::distances(uint32_t source) const {
    if (source >= state_->n) throw std::out_of_range("BFS source");
    char msg[LAGRAPH_MSG_LEN]{};
    Levels level;
    check(LAGr_BreadthFirstSearch(&level.vector, nullptr, state_->graph, source, msg), "LAGr_BreadthFirstSearch", msg);
    // The pinned SuiteSparse LAGraph returns INT32 levels for n <= INT32_MAX.
    // Export the bitmap once, then fill the caller's dense array in one linear pass.
    GrB_Type type = nullptr;
    uint64_t n = 0, mapped = 0, bitmap_bytes = 0, value_bytes = 0;
    bool iso = false;
    check(GxB_Vector_export_Bitmap(&level.vector, &type, &n, &level.bitmap, &level.data,
                                   &bitmap_bytes, &value_bytes, &iso, &mapped, nullptr), "export BFS levels");
    if (type != GrB_INT32 || n != state_->n) throw std::runtime_error("unexpected BFS vector type or length");
    const auto values = static_cast<const int32_t*>(level.data);
    std::vector<int32_t> out(n);
    if (mapped == n && !iso) {
        std::copy_n(values, n, out.begin());
    } else {
        for (size_t i = 0; i < out.size(); ++i)
            out[i] = level.bitmap[i] ? values[iso ? 0 : i] : -1;
    }
    state_->extract_bytes = bitmap_bytes + value_bytes + out.capacity() * sizeof(int32_t);
    return out;
}
