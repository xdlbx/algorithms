# Collection format

An algorithm’s GitHub landing page begins with its name, one paragraph describing the problem and contract, then links to the paper, proof, release and usage. The seven second-level headings are identical across the collection. The performance section shows the comparison chart, strongest eligible baselines and both gains and losses. Distinct research results fit under third-level headings. The usage table and language figures follow Python, Java, Rust, Ruby, then C++ where supplied.

Language guides share an API overview, a direct source example, a local package example, tests and version information. Benchmark guides retain the commands needed for their own runtime and input corpus. Keep the per-algorithm package version consistent across manifests and document the exact version tag.

The canonical paper uses the shared [page and chart implementation](paper_style.py). Page one presents the question, algorithm, verified result, example and one workload across languages. Subsequent pages give the method, paired comparison, one chapter per language and experiment-specific appendices. Primary performance figures show the median of same-input baseline/candidate time ratios. Values above one favor the candidate. Absolute times include units and the control’s name. Timer-limited cells are labeled. Published historical source material in an archive retains its original pagination.

Run `python check_publications.py` with pypdf installed to check the collection’s current papers, their README section order and the language guides. Rebuild the sorting PDFs with `python build_sort_papers.py` and each interval PDF with the documented generator in its own `python/paper/` directory. ReportLab is required for both builds.
