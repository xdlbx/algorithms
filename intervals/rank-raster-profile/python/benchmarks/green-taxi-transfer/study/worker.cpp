#include <bit>
#include "unrolled.hpp"
#include <chrono>
#include <fstream>
#include <iostream>
#include <sstream>
using namespace std;
vector<string> split(const string& s,char d){istringstream f(s);vector<string> v;string a;while(getline(f,a,d))v.push_back(a);return v;}
int main(int argc,char** argv){
    if(argc!=3)return 2;
    ifstream manifest(argv[1]);ofstream out(argv[2]);if(!manifest||!out)return 3;
    out<<"language,family,stage,id,n,w,rep,method,order,elapsed_ns,calls,profile\n";
    string line;getline(manifest,line);
    while(getline(manifest,line)){
        auto f=split(line,',');int n=stoi(f[3]),rep=stoi(f[5]);U w=stoull(f[4]);V keys(n);
        ifstream raw(f[6],ios::binary);if(!raw.read((char*)keys.data(),n*8)||raw.peek()!=EOF)return 4;
        if constexpr(std::endian::native!=std::endian::little)for(auto& v:keys)v=__builtin_bswap64(v);
        Expected expected;for(auto p:split(f[7],'|')){auto a=split(p,':');expected.emplace_back(stoi(a[0]),stoull(a[1]));}
        int order=0;
        for(auto name:split(f[8],'|')){
            Checked fn=unrolled_registry.at(name);
            if(!fn(keys,w,expected)) throw runtime_error("warmup mismatch: "+name);
            U elapsed=0;unsigned calls=0,chunk=1;
            while(true){
                auto start=chrono::steady_clock::now();
                for(unsigned i=0;i<chunk;++i){asm volatile("" ::: "memory");if(!fn(keys,w,expected))throw runtime_error(name+" "+f[0]);}
                elapsed+=max<int64_t>(1,chrono::duration_cast<chrono::nanoseconds>(chrono::steady_clock::now()-start).count());calls+=chunk;
                if(elapsed>=5000000 && calls>=5)break;
                chunk=elapsed>=5000000 ? 1 : max<U>(1,min<U>(4096,((5500000-elapsed)*calls+elapsed-1)/elapsed));
            }
            out<<"C++,"<<f[0]<<','<<f[1]<<','<<f[2]<<','<<n<<','<<w<<','<<rep<<','<<name<<','<<order++<<','<<elapsed<<','<<calls<<','<<f[7]<<'\n';
        }
    }
}
