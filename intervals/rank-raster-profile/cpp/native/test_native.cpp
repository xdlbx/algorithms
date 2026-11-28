#include "rank_raster.h"
#include <algorithm>
#include <array>
#include <cstring>
#include <vector>

int main() {
    std::array<uint64_t,4> keys = {0,0,1,3};
    uint64_t output[8] = {};
    size_t used = 0;
    if (rr_profile(keys.data(),4,3,output,3,&used) || used != 2 ||
        output[0]!=2 || output[1]!=1 || output[2]!=3 || output[3]!=2) return 1;
    if (rr_profile(keys.data(),4,0,output,3,&used) != 2) return 2;
    if (rr_profile(keys.data(),4,3,output,1,&used) != 2) return 3;
    if (rr_profile(nullptr,0,UINT64_MAX,output,1,&used) ||
        used != 1 || output[0] || output[1]!=UINT64_MAX) return 4;
    std::array<unsigned char,33> unaligned;
    std::memcpy(unaligned.data()+1,keys.data(),32);
    if (rr_profile(unaligned.data()+1,4,3,output,3,&used) || output[0]!=2) return 5;
    std::array<uint64_t,3> outside={4,UINT64_MAX,6};
    if (rr_profile(outside.data(),3,2,output,2,&used) != 2) return 6;
    for (size_t n : {65535u,65536u,1000000u}) {
        std::vector<uint64_t> input(n);
        for(size_t i=0;i<n;i++) input[i]=UINT64_MAX-n+i;
        if (rr_profile(input.data(),n,4,output,4,&used) || used!=1 ||
            output[0]!=4 || output[1]!=4) return 7;
    }
    return 0;
}
