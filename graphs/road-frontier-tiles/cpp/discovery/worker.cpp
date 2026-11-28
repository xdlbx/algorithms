#include "traversal.hpp"
#include "lagraph_adapter.hpp"
#include <chrono>
#include <fstream>
#include <iostream>
#include <numeric>
#include <omp.h>
#include <random>
#include <stdexcept>
#include <string>

#define main ignored_upstream_gap_cli
#include "bfs.cc"
#undef main
#include "gap_distance.inc"

using road::Answer;
using road::Csr;
using road::Vertex;
using Clock=std::chrono::steady_clock;
static std::uint64_t ns(Clock::time_point start) {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
}
static void expect(bool ok,const std::string& message) { if(!ok) throw std::runtime_error(message); }
static constexpr std::array methods{"tiles","fifo","frontier","sorted-frontier","gap-parents","gap-levels","lagraph-levels"};

static Graph gap_graph(const Csr& g) {
    auto edges=std::make_unique<NodeID[]>(g.neighbors.size());
    std::copy(g.neighbors.begin(),g.neighbors.end(),edges.get());
    auto rows=std::make_unique<NodeID*[]>(g.offsets.size());
    for(std::size_t i=0;i<g.offsets.size();++i) rows[i]=edges.get()+g.offsets[i];
    return Graph(g.size(),rows.release(),edges.release());
}

static Answer decode(const pvector<NodeID>& parent,Vertex root,std::uint64_t& path_bytes) {
    Answer levels(parent.size(),-1); levels[root]=0;
    std::vector<NodeID> path;
    for(std::size_t u=0;u<parent.size();++u) {
        if(parent[u]<0 || levels[u]>=0) continue;
        path.clear(); auto v=static_cast<NodeID>(u);
        while(levels[v]<0) { path.push_back(v); v=parent[v]; }
        auto level=levels[v];
        for(auto i=path.rbegin();i!=path.rend();++i) levels[*i]=++level;
    }
    path_bytes=path.capacity()*sizeof(NodeID);
    return levels;
}

template<class Read>
static void query(int method,const Csr& g,const Graph& gap,LAGraphDistances& lag,
                  Vertex root,int threads,std::uint64_t& workspace,Read&& read) {
    const auto gap_bytes=8*g.size()+16*((g.size()+63)/64)+65536ULL*threads;
    switch(method) {
        case 0: read([&]{return road::tiles(g,root,workspace);}); break;
        case 1: read([&]{return road::fifo(g,root,workspace);}); break;
        case 2: read([&]{return road::frontier<false>(g,root,workspace);}); break;
        case 3: read([&]{return road::frontier<true>(g,root,workspace);}); break;
        case 4: read([&]{
            auto parent=DOBFS(gap,root);
            std::uint64_t bytes=0;
            auto levels=decode(parent,root,bytes);
            workspace=std::max<std::uint64_t>(gap_bytes,8*g.size()+bytes);
            return levels;}); break;
        case 5: workspace=gap_bytes; read([&]{return DistanceDOBFS(gap,root);}); break;
        case 6: read([&]{return lag.distances(root);}); workspace=lag.last_workspace_bytes(); break;
        default: throw std::invalid_argument("unknown method");
    }
}

static std::pair<Csr,std::array<Vertex,8>> load_graph(const std::string& path) {
    std::ifstream f(path,std::ios::binary);
    f.exceptions(std::ios::failbit|std::ios::badbit);
    char magic[8]; f.read(magic,8);
    expect(std::string(magic,8)=="ROADCSR1","wrong graph format");
    static_assert(std::endian::native==std::endian::little);
    auto read=[&](auto* p,std::size_t n){ f.read(reinterpret_cast<char*>(p),n*sizeof(*p)); };
    Vertex n=0,m=0; read(&n,1); read(&m,1);
    std::array<Vertex,8> roots; read(roots.data(),roots.size());
    Csr g; g.offsets.resize(std::size_t(n)+1); g.neighbors.resize(m);
    read(g.offsets.data(),g.offsets.size()); read(g.neighbors.data(),g.neighbors.size());
    expect(g.offsets.front()==0 && g.offsets.back()==m && std::is_sorted(g.offsets.begin(),g.offsets.end()),"invalid offsets");
    for(auto v:g.neighbors) expect(v<n,"invalid neighbor");
    for(auto r:roots) expect(r<n,"invalid root");
    return {std::move(g),roots};
}

static std::uint64_t fingerprint(const Answer& a) {
    std::uint64_t h=14695981039346656037ULL;
    for(auto x:a) {h ^= static_cast<std::uint32_t>(x); h *= 1099511628211ULL;}
    return h;
}

static Csr from_edges(std::size_t n,std::vector<std::pair<Vertex,Vertex>> pairs) {
    std::vector<std::vector<Vertex>> adj(n);
    for(auto [a,b]:pairs) {adj.at(a).push_back(b);adj.at(b).push_back(a);}
    Csr g; g.offsets.push_back(0);
    for(auto& row:adj) {
        std::sort(row.begin(),row.end());
        row.erase(std::unique(row.begin(),row.end()),row.end());
        g.neighbors.insert(g.neighbors.end(),row.begin(),row.end());
        g.offsets.push_back(g.neighbors.size());
    }
    return g;
}

static void selftest() {
    std::vector<std::pair<Vertex,Vertex>> mixed{{0,1},{0,2},{1,3},{2,3},{3,4},{5,6},{1,2}};
    std::vector<std::pair<Vertex,Vertex>> wide;
    for(Vertex i=1;i<513;++i) {
        wide.emplace_back(0,i); wide.emplace_back(i,512+i); wide.emplace_back(512+i,1025);
    }
    std::size_t queries=0;
    for(auto g:{from_edges(11,mixed),from_edges(1030,wide)}) {
        auto gap=gap_graph(g); LAGraphDistances lag(g.offsets,g.neighbors); lag.set_threads(1); omp_set_num_threads(1);
        for(Vertex root:std::array<Vertex,5>{0,1,4,6,Vertex(g.size()-1)}) {
            auto truth=road::oracle(g,root);
            for(int method=0;method<int(methods.size());++method) {
                std::uint64_t workspace=0;
                query(method,g,gap,lag,root,1,workspace,[&](auto operation) {
                    auto got=operation();
                    expect(got.size()==truth.size() && std::equal(truth.begin(),truth.end(),got.begin()),methods[method]);
                });
                ++queries;
            }
        }
    }
    std::cout<<queries<<" complete graph/root/method answers passed\n";
}

static void run(const std::string& graph,const std::string& worker,const std::string& out) {
    const auto t0=Clock::now();
    auto [g,roots]=load_graph(graph); auto load_ns=ns(t0);
    auto t=Clock::now(); auto gap=gap_graph(g); auto gap_ns=ns(t);
    int default_gap=omp_get_max_threads();
    t=Clock::now(); LAGraphDistances lag(g.offsets,g.neighbors); auto lag_ns=ns(t);
    const int default_lag=lag.default_threads();
    std::ofstream metadata(out+"/construction-"+worker+".csv");
    metadata<<"method,build_ns,prepared_payload_bytes,default_threads\n";
    metadata<<"native,"<<load_ns<<','<<4*(g.offsets.capacity()+g.neighbors.capacity())<<",1\n";
    metadata<<"gap,"<<gap_ns<<','<<sizeof(NodeID*)*(g.size()+1)+sizeof(NodeID)*g.neighbors.size()<<','<<default_gap<<"\n";
    metadata<<"lagraph,"<<lag_ns<<','<<lag.graph_bytes()<<','<<default_lag<<"\n";
    metadata.close();
    std::array<Answer,8> answers;
    std::array<std::uint64_t,8> signatures; std::array<std::size_t,8> reached; std::array<std::int32_t,8> maxlevel;
    for(std::size_t k=0;k<roots.size();++k) {
        answers[k]=road::oracle(g,roots[k]); signatures[k]=fingerprint(answers[k]);
        reached[k]=std::count_if(answers[k].begin(),answers[k].end(),[](auto x){return x>=0;});
        maxlevel[k]=*std::max_element(answers[k].begin(),answers[k].end());
    }
    std::ofstream csv(out+"/worker-"+worker+".csv");
    csv<<"worker,panel,round,order,method,root_index,source,threads,elapsed_ns,slots,reached,max_distance,oracle_fingerprint,workspace_bytes\n";
    std::mt19937 rng(worker=="A"?86211:86212);
    int sequence=0;
    for(bool parallel: {false,true}) {
        lag.set_threads(parallel?default_lag:1); omp_set_num_threads(parallel?default_gap:1);
        for(int round=1;round<=(parallel?1:3);++round) {
            std::vector<std::pair<int,int>> schedule;
            for(int k=0;k<8;++k) for(int m=parallel?4:0;m<7;++m) schedule.emplace_back(k,m);
            std::shuffle(schedule.begin(),schedule.end(),rng);
            for(auto [k,m]:schedule) {
                std::uint64_t workspace=0,elapsed=0;
                const int threads=parallel?(m==6?default_lag:default_gap):1;
                query(m,g,gap,lag,roots[k],threads,workspace,[&](auto operation) {
                    auto start=Clock::now(); auto got=operation(); elapsed=ns(start);
                    expect(got.size()==answers[k].size() && std::equal(answers[k].begin(),answers[k].end(),got.begin()),
                           "distance mismatch for "+std::string(methods[m])+" root "+std::to_string(roots[k]));
                });
                csv<<worker<<','<<(parallel?"default":"single")<<','<<round<<','<<++sequence<<','<<methods[m]<<','<<k<<','
                   <<roots[k]<<','<<threads<<','<<elapsed<<','<<g.size()<<','<<reached[k]<<','<<maxlevel[k]<<','<<signatures[k]<<','<<workspace<<'\n';
                csv.flush();
            }
            std::cerr<<"worker "<<worker<<" "<<(parallel?"default":"single")<<" round "<<round<<" passed\n";
        }
    }
}
int main(int argc,char** argv) {
    try {
        if(argc==2 && std::string(argv[1])=="--check") selftest();
        else if(argc==4 && (std::string(argv[2])=="A" || std::string(argv[2])=="B")) run(argv[1],argv[2],argv[3]);
        else throw std::invalid_argument("worker --check | worker graph.bin A|B outdir");
        return 0;
    } catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}
}
