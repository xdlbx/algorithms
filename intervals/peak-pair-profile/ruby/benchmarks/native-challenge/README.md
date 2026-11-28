# Compiled challenger on the ZJIT result

The full pure-Ruby ZJIT panel admitted the 5-second Google job-submission cell within the managed methods. This follow-up ran the same 16 source blocks through three existing compiled C++ alternatives called from Ruby, charging packing, the C++ adapter copy and the full sparse return. Two shuffled Ruby workers timed three checked batches per method and block. Lower candidate/control ratios favor Ruby.

| Worker | Arm | Groups | Wins | Median candidate / fastest native |
|---|---|---:|---:|---:|
| 1 | confirmation | 8 | 0 | 6.65 |
| 1 | discovery | 8 | 0 | 8.31 |
| 2 | confirmation | 8 | 0 | 6.44 |
| 2 | discovery | 8 | 0 | 8.69 |

Compile from this directory with `c++ -O3 -std=c++20 -fPIC -shared bridge.cpp -o libchallenge.so`. Run `ruby --zjit measure.rb /path/to/fixtures ./libchallenge.so output.csv 1` and repeat with worker 2.
