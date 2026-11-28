# Python and Ruby execution modes

The same five sorting APIs, two interval-counting APIs and both public native Mean-Width bindings were exercised under nine execution modes on one Apple M1 Pro. Each mode used the same checked fixture bytes and complete-output tests. The operating-mode study supplements the original release experiments. [Every method and cell](summary.csv) · [Raw trials](raw/)

| Language | Execution modes measured |
|---|---|
| Python | CPython 3.12.13 source, Cython 3.3.2 extensions built from the same seven source modules on CPython, PyPy 8.0.1 / Python 3.12.15 with JIT enabled and disabled |
| Ruby | CRuby 4.0.6 interpreter, YJIT, ZJIT, JRuby 10.1.3.0 on Corretto 25 with default JIT and with Ruby bytecode compilation disabled |

The Cython build disables annotation coercion and inferred machine types to preserve Python integer semantics through the full uint64 range. Native Mean-Width calls in each mode include list or Array validation, marshalling and writeback. A standard sort through the same native loader isolates the effect of the algorithm. Three 65,536-key sort families use nine paired trials. Four interval family/size cells use eight trials after one discarded warm-up. Timings exclude loading the executable. JIT warm-up is limited and all runs share a host. The JRuby interpreter flag turns off JRuby's own compilation while the JVM operates normally.

The CPython and Cython sort panels include NumPy list-roundtrip controls. CRuby includes Numo roundtrip, guarded library sort and a tally implementation. PyPy and JRuby use their own runtime baselines and standard sort through the identical FFI as the candidate. A different control set changes what a timing ratio means. Interval controls include scalar and difference projection, the previous counter, endpoint sweep, and dense/bitset methods when applicable. The Cython experiment compiled the seven candidate modules and used the ordinary controls. These conditions limit generalization to new runtimes.

On shuffled timestamps the CPython native binding retained a large median advantage with one losing repetition in this run. Its CPython stride-three cell won nine of nine. Under PyPy's JIT, several pure-language routes became competitive and the native binding lost its median timestamp lead. CRuby's native timestamp route won on all nine inputs with its interpreter, YJIT and ZJIT. The uncompiled Python and Ruby ports remain in the same repository paths. Inspect the raw times, losses and dispersion before applying a result to a new workload.

## Reproduction

Generate the sort inputs and two native libraries using the [sorting qualification protocol](../release-qualification/replay.sh). Generate the interval files using the [interval qualification generator](../../../../../intervals/phase-window-counter/python/benchmarks/release-qualification/interval-confirm/generate.py). Supply CPython with NumPy, setuptools and Cython, a PyPy executable, plus Ruby with Fiddle, CSV and numo-narray-alt. Set PYTHON, PYPY and RUBY as needed.

~~~sh
sh run.sh /abs/native-fixtures/manifest.csv /abs/interval-fixtures /abs/public-native.so /abs/std-loader.so /abs/mode-results
JRUBY_JAR=/abs/jruby-complete-10.1.3.0.jar JAVA=/abs/jdk/bin/java sh jruby.sh /abs/native-fixtures/manifest.csv /abs/interval-fixtures /abs/public-native.so /abs/std-loader.so /abs/mode-results
~~~

The scripts also accept macOS dylib paths. To summarize new data, place the individual CSVs in the raw subdirectory of a separate copy of this study and run python3 summarize.py. Native container-only controls are excluded from list/Array claims. The final column is the median of paired fractional time savings, multiplied by 100. Negative values mean the implementation took longer.
