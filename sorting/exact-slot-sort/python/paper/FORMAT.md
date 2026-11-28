# Collection format

| Page | Keep visible | Put within reach |
|---|---|---|
| Research queue | Ranked table with the next experiment, practical use, score and effort. Explain the leading choice and ties. | Full ratings and sources, a worked example for each proposal, and the experimental protocol. |
| Study README | Release decision, measured competitor, one practical example and the comparison charts. | Per-language results, proof details, reproduction steps and references under stable headings. |
| Language guide | Workload-specific verdict, API, first runnable source example and pinned installation. | Additional build options, test frameworks, coverage and benchmark commands. |
| Paper | The practical question, worked example, verified result and measurement scope on page one. | Methods, proofs, figures, controls and per-language measurements in the following pages. |

Give each result its workload, runtime or machine and comparison method. A mixed result needs both the win and the loss. Keep scores and headline comparisons outside collapsed sections. Use links or clearly labeled disclosures for repeated methods and long tables. Preserve heading links so a reader arriving from another page can find the evidence directly.

Check the opening queue and release tables in GitHub at phone width. Short labels should leave room for the application, and a number should stay with its unit.

Each qualified language has its own tag and package. Link its decision and tested installation. Report the limits of the proof, the strongest executable check, what an attempted refinement changed, and the evidence that justified continuing or stopping. [Release policy](../release/) · [Package checks](../release/consumers/) · [Six-hour refinement policy](../../../../RESEARCH_QUEUE.md#following-up-on-a-promising-mechanism)

Show the original-work CC0 notice near the title. Link proof and platform badges to the corresponding check. Keep historical timing evidence and published version pins when adding a replication. [Reuse terms](../../../../README.md#reuse) · [Platform evidence](../release/platforms/)

## Publication checks

From the repository root, run `python3 sorting/exact-slot-sort/python/paper/check_publications.py` with pypdf to verify paper structure and guide navigation. Run `python3 sorting/exact-slot-sort/python/release/performance_guide.py` to check the displayed comparisons against the benchmark data. [Fastest measured alternatives](../release/alternatives.md)

Use the shared page and chart functions in the paper generators. Show the named baseline, units, timing boundary and input size for performance figures. Identify a replay of public data and any adaptation of an official benchmark driver. The sorting papers use `build_sort_papers.py`. Each interval study identifies its own generator. The generators use ReportLab. [Paper and chart functions](paper_style.py)
