#pragma once
#include <cstdint>
#include <memory>
#include <vector>

// A prepared, symmetric CSR graph. The process owns one LAGraph runtime.
class LAGraphDistances {
public:
    LAGraphDistances(const std::vector<uint32_t>& offsets, const std::vector<uint32_t>& neighbors);
    ~LAGraphDistances();
    LAGraphDistances(const LAGraphDistances&) = delete;
    LAGraphDistances& operator=(const LAGraphDistances&) = delete;
    int default_threads() const;
    void set_threads(int n);
    std::vector<int32_t> distances(uint32_t source) const;
    uint64_t graph_bytes() const;
    // Output and exported buffers during materialization. Excludes BFS-internal temporaries.
    uint64_t last_workspace_bytes() const;
private:
    struct State;
    std::unique_ptr<State> state_;
};
