#include "strong.hpp"
#include <array>
#include <functional>
#include <iostream>
#include <random>
#include <stdexcept>
int main() {
    using namespace strengthened;
    std::size_t checked=0;
    auto test=[&](const Keys& input) {
        Keys sorted=input;
        std::sort(sorted.begin(),sorted.end());
        for(auto fn: {bitmap,counting,progression,gcd_bitmap}) {
            Keys actual=input;
            fn(actual);
            if(actual!=sorted)throw std::runtime_error("bad sorted output");
            ++checked;
        }
    };
    Keys xs;const Key hi=~Key{0};
    std::array<Key,6> alphabet={0,1,7,Key(1)<<63,hi-1,hi};
    std::function<void(int)> visit=[&](int depth) {
        test(xs);
        if(depth==0)return;
        for(Key x:alphabet) { xs.push_back(x);visit(depth-1);xs.pop_back(); }
    };
    visit(5);
    std::mt19937_64 rng(618978);
    for(auto n:{2u,3u,11u,63u,64u,65u,129u})for(Key step:
        {Key(1),Key(2),Key(3),Key(60),Key(512),hi/(n-1)}) {
        Key base=hi-step*(n-1);
        Keys v;
        for(unsigned i=0;i<n;++i)v.push_back(base+i*step);
        std::shuffle(v.begin(),v.end(),rng);test(v);
        v[1]=v[0];test(v);
        v[0]^=Key(1)<<63;test(v);
    }
    std::cout << checked << " full-output comparisons passed\n";
}
