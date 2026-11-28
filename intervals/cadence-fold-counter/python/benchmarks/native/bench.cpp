#include "controls.hpp"
#include <chrono>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
using namespace std;
vector<string> split(const string& s,char delimiter){
    istringstream in(s);vector<string> out;string f;while(getline(in,f,delimiter))out.push_back(f);return out;
}
int main(int argc,char** argv){
    if(argc!=3)return 2;
    string base=argv[1];ifstream in(base+"/schedule.csv");ofstream out(argv[2]);
    if(!in || !out)return 3;
    out<<"language,family,n,w,c,rep,method,order,elapsed_ns,calls,result\n";
    string line;getline(in,line);map<string,unsigned> batches;
    while(getline(in,line)){
        auto f=split(line,',');size_t n=stoull(f[1]);u64 w=stoull(f[2]),expected=stoull(f[7]);unsigned c=stoul(f[3]),rep=stoul(f[4]);Keys keys(n);
        ifstream raw(base+"/"+f[5],ios::binary);
        if(!raw.read((char*)keys.data(),n*8)||raw.peek()!=EOF)throw runtime_error("bad binary fixture");
        if constexpr(endian::native!=endian::little)for(auto& k:keys)k=__builtin_bswap64(k);
        unsigned order=0;
        for(const auto& name:split(f[8],'|')){
            Counter fn=methods.at(name);string batchKey=f[0]+"/"+f[1]+"/"+name;
            unsigned calls=0,chunk=rep?batches.at(batchKey):1;u64 ns=0,result=0;
            do{
                auto start=chrono::steady_clock::now();
                for(unsigned k=0;k<chunk;k++){
                    asm volatile("" ::: "memory");
                    result=fn(keys,w,c);
                    if(result!=expected)throw runtime_error(name+" "+f[0]+" "+to_string(result)+" != "+to_string(expected));
                }
                ns+=max<int64_t>(1,chrono::duration_cast<chrono::nanoseconds>(chrono::steady_clock::now()-start).count());calls+=chunk;
                if(!rep || ns>=250000 || calls==4096)break;
                chunk=min<u64>(4096-calls,((500000-ns)*calls+ns-1)/ns);
            }while(true);
            if(!rep)batches[batchKey]=min<u64>(4096,(500000+ns-1)/ns);
            out<<"C++,"<<f[0]<<','<<n<<','<<w<<','<<c<<','<<rep<<','<<name<<','<<order++<<','<<ns<<','<<calls<<','<<result<<'\n';
        }
    }
}
