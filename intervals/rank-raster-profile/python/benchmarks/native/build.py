import argparse,os,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('build',type=Path);args=p.parse_args()
 repo=args.repo.resolve();b=args.build.resolve();b.mkdir(parents=True,exist_ok=True)
 peak=repo/'intervals/peak-pair-profile/python/benchmarks/native';rank=repo/'intervals/rank-raster-profile'
 cc=os.environ.get('CXX','c++');java=Path(os.environ['JAVA_HOME'])/'bin'
 src=(peak/'bench.cpp').read_text().replace('#include "peak.hpp"','#include "full_registry.hpp"').replace('Profile expected;','Expected expected;').replace('Fn fn=methods.at(name);','Checked fn=registry.at(name);').replace('auto result=fn(keys,w);if(result!=expected)','if(!fn(keys,w,expected))')
 (b/'bench.cpp').write_text(src)
 ver=(peak/'verify.cpp').read_text().replace('#include "peak.hpp"','#include "full_registry.hpp"').replace('for(auto [m,fn]:methods)', 'Expected expected(ref.begin(),ref.end());for(auto [m,fn]:registry)').replace('if(fn(x,w)!=ref)','if(!fn(x,w,expected))')
 (b/'verify.cpp').write_text(ver)
 src=(peak/'Bench.java').read_text().replace('Peak.methods.get(name)','FullRegistry.methods.get(name)')
 (b/'Bench.java').write_text(src)
 ver=(peak/'Verify.java').read_text().replace('Peak.methods.entrySet()','FullRegistry.methods.entrySet()')
 (b/'Verify.java').write_text(ver)
 for s in ('bench','verify'):subprocess.run([cc,'-std=c++20','-O3','-march=native','-I',HERE,'-I',peak,'-I',rank/'cpp',b/(s+'.cpp'),'-o',b/s],check=True)
 subprocess.run([java/'javac','--add-modules','jdk.incubator.vector','-d',b,rank/'java/RankRasterProfile.java',peak/'Peak.java',peak/'Envelope.java',HERE/'FullRegistry.java',HERE/'Controls.java',HERE/'Tuned.java',b/'Bench.java',b/'Verify.java'],check=True)
if __name__=='__main__':main()
