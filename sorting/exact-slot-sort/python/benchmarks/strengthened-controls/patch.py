from pathlib import Path
import shutil, sys
here=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve()
sorting=repo/'sorting';exact=sorting/'exact-slot-sort';mw=sorting/'mean-width-pair-sort'
names=['bitmap-64n','histogram-16n','verified-progression','gcd-bitmap']
cpp=['bitmap','counting','progression','gcd_bitmap']
java=['bitmap','counting','progression','gcdBitmap']
rust=['bounded_bitmap','fitted_counting','progression','gcd_bitmap']

p=exact/'cpp/benchmarks/benchmark.cpp';t=p.read_text();shutil.copyfile(here/'strong.hpp',p.parent/'strong.hpp')
old='{"compressed-counting",[](Keys& x){gridbench::compressed_counting_sort(x);return Route::trivial;}}'
assert old in t
p.write_text('#include "strong.hpp"\n'+t.replace(old,old+',\n'+',\n'.join('    {"'+name+'",[](Keys& x){strengthened::'+fn+'(x);return Route::trivial;}}' for name,fn in zip(names,cpp))))
p=exact/'java/benchmarks/Benchmark.java';t=p.read_text();old='new Method("matched-bucket", Benchmark::matchedBucket)'
assert old in t
p.write_text(t.replace(old,old+',\n'+',\n'.join('          new Method("'+name+'", Strong::'+fn+')' for name,fn in zip(names,java))))
for f in ('Strong.java','StrongTest.java'):shutil.copyfile(here/f,p.parent/f)
p=exact/'rust/benchmarks/src/main.rs';t=p.read_text();old='("matched-bucket", matched_bucket),'
assert old in t
p.write_text('mod strengthened;\n'+t.replace(old,old+'\n'+'\n'.join(f'    ("{name}", strengthened::{fn}),' for name,fn in zip(names,rust))))
shutil.copyfile(here/'strengthened.rs',p.parent/'strengthened.rs')

abi=mw/'cpp/native';t=(abi/'mean_width_pair_sort.cpp').read_text()
a=t.index('        int result;');b=t.index('        std::memcpy(buffer',a)
t=t[:a]+'        STRONG_METHOD(keys);\n        int result = MWPS_PLACED;\n'+t[b:]
extra = ['#include "../../../'+slug+'/cpp/sort.hpp"' for slug in ('exact-slot-sort','one-spill-sort','twin-bucket-sort','any-spacing-pair-sort')]
(abi/'control.cpp').write_text('#include "strong.hpp"\n'+'\n'.join(extra)+'\n'+t)
shutil.copyfile(here/'strong.hpp',abi/'strong.hpp')
