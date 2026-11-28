#pragma once
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <deque>
#include <span>
#include <vector>

namespace road {
using Vertex=std::uint32_t;
using Answer=std::vector<std::int32_t>;

struct Csr {
    std::vector<Vertex> offsets, neighbors;
    std::size_t size() const { return offsets.size()-1; }
    std::span<const Vertex> row(Vertex u) const {
        return std::span(neighbors).subspan(offsets[u],offsets[u+1]-offsets[u]);
    }
};

inline Answer oracle(const Csr& g, Vertex root) {
    Answer answer(g.size(),-1);
    std::deque<Vertex> todo{root}; answer[root]=0;
    while (!todo.empty()) {
        Vertex u=todo.front(); todo.pop_front();
        for (Vertex v:g.row(u)) if (answer[v]==-1) {
            answer[v]=answer[u]+1; todo.push_back(v);
        }
    }
    return answer;
}

inline Answer fifo(const Csr& g, Vertex root,std::uint64_t& workspace) {
    Answer ds(g.size(),-1);
    std::vector<Vertex> queue; queue.reserve(g.size());
    ds[root]=0; queue.push_back(root);
    for (std::size_t i=0;i<queue.size();++i) {
        Vertex u=queue[i];
        for (Vertex v:g.row(u)) if(ds[v]<0) {
            ds[v]=ds[u]+1; queue.push_back(v);
        }
    }
    workspace=4*(ds.capacity()+queue.capacity());
    return ds;
}

template<bool Sort>
Answer frontier(const Csr& g,Vertex root,std::uint64_t& workspace) {
    Answer ds(g.size(),-1); ds[root]=0;
    std::vector<Vertex> now{root},next;
    for (std::int32_t level=1;!now.empty();++level) {
        if constexpr (Sort) std::sort(now.begin(),now.end());
        for (Vertex u:now) for (Vertex v:g.row(u)) if(ds[v]<0) {
            ds[v]=level; next.push_back(v);
        }
        now.clear(); now.swap(next);
    }
    workspace=4*(ds.capacity()+now.capacity()+next.capacity());
    return ds;
}

struct Bank {
    std::vector<std::array<std::uint64_t,4>> masks;
    std::vector<std::uint8_t> active;
    std::vector<Vertex> touched;
    explicit Bank(std::size_t tiles):masks(tiles),active(tiles){}
    void insert(Vertex u) {
        Vertex t=u/256;
        if(!active[t]) { active[t]=1; touched.push_back(t); }
        masks[t][(u%256)/64] |= UINT64_C(1)<<(u%64);
    }
    std::uint64_t bytes() const {return 32*masks.capacity()+active.capacity()+4*touched.capacity();}
};

inline Answer tiles(const Csr& g,Vertex root,std::uint64_t& workspace) {
    Answer ds(g.size(),-1); ds[root]=0;
    Bank now((g.size()+255)/256),next(now.active.size());
    now.insert(root);
    for (std::int32_t depth=1; !now.touched.empty(); ++depth) {
        for (Vertex t:now.touched) {
            for (Vertex w=0;w<4;++w) {
                auto bits=now.masks[t][w];
                while(bits) {
                    Vertex u=t*256+w*64+std::countr_zero(bits);
                    bits &= bits-1;
                    for (Vertex v:g.row(u)) if (ds[v]<0) {
                        ds[v]=depth; next.insert(v);
                    }
                }
                now.masks[t][w]=0;
            }
            now.active[t]=0;
        }
        now.touched.clear(); std::swap(now,next);
    }
    workspace=4*ds.capacity()+now.bytes()+next.bytes();
    return ds;
}
} // namespace road
