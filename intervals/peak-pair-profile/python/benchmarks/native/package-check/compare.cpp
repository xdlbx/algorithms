#include "peak_pair_profile.hpp"
#include "cadence_fold_counter.hpp"
#include "peak.hpp"
#include "cadence.hpp"
#include <chrono>
#include <fstream>
#include <iostream>
#include <sstream>
using namespace std;
vector<string> split(const string& s,char d){istringstream f(s);vector<string>v;string a;while(getline(f,a,d))v.push_back(a);return v;}
template<class F>void measure(F fn,const string& prefix,ostream& out){
 unsigned calls=0,chunk=1;uint64_t ns=0;
 do{auto start=chrono::steady_clock::now();for(unsigned j=0;j<chunk;j++){asm volatile("" ::: "memory");if(!fn())throw runtime_error("incorrect return "+prefix);}
 ns+=max<int64_t>(1,chrono::duration_cast<chrono::nanoseconds>(chrono::steady_clock::now()-start).count());calls+=chunk;
 if(ns>=250000||calls>=4096)break;chunk=min<uint64_t>(4096-calls,((500000-ns)*calls+ns-1)/ns);}while(true);
 out<<prefix<<','<<ns<<','<<calls<<'\n';
}
int main(int argc,char** argv){
 if(argc!=3)return 1;ifstream in(argv[1]);ofstream out(argv[2]);string line;getline(in,line);
 out<<"algorithm,source,stage,id,n,w,c,worker,language,method,elapsed_ns,calls\n";
 while(getline(in,line)){
 auto f=split(line,',');V keys(stoul(f[4]));uint64_t w=stoull(f[5]);unsigned c=stoul(f[6]);ifstream binary(f[7],ios::binary);if(!binary.read((char*)keys.data(),keys.size()*8))return 2;
 string pref;for(int j=0;j<7;j++)pref+=f[j]+",";pref+=f[9]+",cpp,";
 for(auto name:split(f[10],'|')){
 if(f[0]=="peak"){research::algorithms::intervals::PeakProfile exp;Profile old;for(auto t:split(f[8],'|')){auto v=split(t,':');exp.emplace_back(stoul(v[0]),stoull(v[1]));old.emplace_back(stoi(v[0]),stoull(v[1]));}
 if(name=="package")measure([&]{return research::algorithms::intervals::peak_pair_profile(keys,w)==exp;},pref+name,out);else measure([&]{return ranked(keys,w)==old;},pref+name,out);
 }else{auto exp=stoull(f[8]);if(name=="package")measure([&]{return research::algorithms::intervals::cadence_fold_count(keys,w,c)==exp;},pref+name,out);else measure([&]{return fold(keys,w,c)==exp;},pref+name,out);}
 }}
}
