# Language usage and potential catalog reach

Stack Overflow's 2026 survey asked which programming, scripting and markup languages respondents had used extensively over the previous year. Of 30,903 valid survey respondents in 169 countries, 14,099 answered this optional multiple-choice language question. The publisher recruited via Stack Overflow web properties and an opt-in email list. This measures self-reported prevalence in this sample. The fielding interval was June 23–August 5, 2026. [Published counts](https://survey.stackoverflow.co/2026/technology/data/languages) · [Methodology](https://survey.stackoverflow.co/2026/methodology)

The reproducible roster ranks the named responses by their published counts. It retains combined categories such as HTML/CSS and Bash/Shell. “Other” appears at source row 20 with 733 respondents (5.2%). Omitting that catch-all makes Dart the twentieth named category. Each respondent could choose several languages.

| Named rank | Survey category | Respondents | Share |
|---:|---|---:|---:|
| 1 | JavaScript | 8,742 | 62.0% |
| 2 | SQL | 8,237 | 58.4% |
| 3 | HTML/CSS | 8,212 | 58.2% |
| 4 | Python | 8,184 | 58.0% |
| 5 | Bash/Shell (all shells) | 7,231 | 51.3% |
| 6 | TypeScript | 6,171 | 43.8% |
| 7 | Java | 3,885 | 27.6% |
| 8 | C# | 3,826 | 27.1% |
| 9 | PowerShell | 3,472 | 24.6% |
| 10 | C++ | 3,425 | 24.3% |
| 11 | C | 3,070 | 21.8% |
| 12 | Rust | 2,542 | 18.0% |
| 13 | PHP | 2,490 | 17.7% |
| 14 | Go | 2,332 | 16.5% |
| 15 | Kotlin | 1,524 | 10.8% |
| 16 | Lua | 1,327 | 9.4% |
| 17 | Assembly | 1,020 | 7.2% |
| 18 | Swift | 831 | 5.9% |
| 19 | Ruby | 823 | 5.8% |
| 20 | Dart | 697 | 4.9% |

The [top 30 named language categories](top-30-named.csv) also give respondent counts and published percentages. Ranks 21–30 are R, Nix, GDScript, Visual Basic (.Net), VBA, Groovy, Perl, MATLAB, Zig and MicroPython.

## Unique respondent coverage

Each row below is a union of past-year language responses. A person who reported three included languages counts once. The primary denominator is the 14,099 people who answered any of the language grid's usage, desired-use or AI-use columns. The past-use field was populated for 13,924 of them. The release row counts respondents who used at least one language with a currently qualified entry. The source row includes implementations retained for research. The generator recomputes catalog and Exact Slot Sort coverage from their current eligibility manifests. [Sorting evidence](../../benchmarks/public-workloads/) · [Interval evidence](../../../../../intervals/phase-window-counter/python/benchmarks/release-qualification/) A respondent's language overlap is potential reach. It gives no evidence that the person installed an algorithm, requires unsigned sorting, or achieved a performance improvement.

| Catalog or potential roster | Count with any selected language | Share of 14,099 |
|---|---:|---:|
| Released language somewhere in the catalog (2) | 4,925 | 34.932% |
| Source language somewhere in the catalog (9) | 13,401 | 95.049% |
| Released language for Exact Slot Sort (0) | 0 | 0.000% |
| Source language for Exact Slot Sort (7) | 12,234 | 86.772% |
| Published top 20 named categories | 13,812 | 97.964% |
| Published top 25 named categories | 13,836 | 98.135% |
| Published top 30 named categories | 13,841 | 98.170% |
| Top 20 after removing SQL and HTML/CSS (18 choices) | 13,752 | 97.539% |
| Top 25 after removing SQL and HTML/CSS (23 choices) | 13,792 | 97.823% |
| Top 30 after removing SQL and HTML/CSS (28 choices) | 13,800 | 97.879% |

Moving from the top 20 to 25 adds 24 respondent records. Moving from 25 to 30 adds another five. After dropping SQL and HTML/CSS, restricting the fixed top 20 again to exclude Bash/Shell, PowerShell and Assembly yields 13,661 people (96.893%). For 25 and 30 we also exclude Nix, yielding 13,717 (97.291%) and 13,729 (97.376%). These are explicit choices about native general-purpose libraries. Shell tools, a web frontend or a database extension would have different interfaces and controls. The [full aggregate table](coverage.csv) also includes refilled lists (for example the first 20 choices after excluding SQL and HTML/CSS) and shares among the 13,924 with past-use responses and all 30,903 valid respondents. The latter treats nonresponse as unknown and counts only people with observed matches in the numerator.

The [archived public responses](https://github.com/StackExchange/Survey/tree/9dd5c163b7ec09ce5503f711c37a99dbd80ff3c7/packages/archive/2026) and the published dashboard have small differences in their per-language counts, including 8,182 versus 8,184 for Python. We use the dashboard to rank the languages and the archived response field to compute unions. The [marginal check](marginal-check.csv) lists the differences. The export labels write-ins as “Other, please specify”; the dashboard relabels the displayed category “Other.” The released aggregate counts cannot reconstruct respondent-level overlap on their own.

## How many additional respondents does C# reach?

C# ranked eighth on the published dashboard, with 3,826 respondents. The pinned row-level export contains 3,818 C# respondents. To estimate the additional language overlap from adding the C# research source, we count a respondent only if they selected C# and none of the earlier source languages. Each row compares the same survey population and holds the other languages fixed. [Published C# count](https://survey.stackoverflow.co/2026/technology/data/languages) · [Survey export and dashboard count check](marginal-check.csv)

| Source scope | Language count | Before C# | With C# | Added respondents | C# users already covered |
|---|---:|---:|---:|---:|---:|
| Entire catalog | 8 → 9 | 12,973 | 13,401 | 428 | 3,390 |
| Exact Slot Sort | 6 → 7 | 11,054 | 12,234 | 1,180 | 2,638 |

Exact Slot Sort previously had C++, Go, Java, Python, Ruby and Rust sources. The wider catalog also had JavaScript and Swift. The 428 people newly covered across the catalog are included among the 1,180 newly covered for Exact Slot Sort. These figures describe potential source users in the survey. The release rows above count only languages with a qualified catalog entry. [Full aggregate results](coverage.csv)

## What a port means

JavaScript and TypeScript may share one runtime implementation and evidence when the TypeScript compiles to that same JavaScript. HTML/CSS alone cannot implement a general in-memory unsigned integer sorter. A web page exposing JavaScript sorting is a JavaScript consumer. A SQL experiment needs an explicit database engine, unsigned-key representation, row input and query/output contract. Bash/Shell and PowerShell implementations need to distinguish an interpreter's own work from launching a compiled executable. An assembly implementation needs a named ISA and ABI. Each of those decisions changes what a benchmark compares.

## Reproduction and attribution

Run `python3 roster.py` to reconstruct the CSV from the checked snapshot. Run `python3 roster.py --refresh` to download the publisher's current export, then inspect any changes in the data and the roster. The SHA-256 for the normalized aggregate snapshot retrieved on November 27, 2026 is `db678a16f6519025b45bd1dfb74943aba212391d787cb184bd0d55b962f4d78b`.

Source: Stack Exchange Inc., *Stack Overflow Developer Survey 2026*, “Programming, scripting, and markup languages.” The published survey data are licensed under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) and the database contents under [DbCL 1.0](https://opendatacommons.org/licenses/dbcl/1-0/). This extract adds the named-category ranking and port notes.

## Reproduce respondent unions

Run `python3 coverage.py` to download the official public export at the pinned Git revision into a temporary directory and generate the aggregate tables. Alternatively run `python3 coverage.py /path/to/survey_results_public.csv`. SHA-256 of the official Git LFS object is `ad520b4d5d71f240141e63f0d6f81a3b1898cbdc69efe9ea985496533b15fc2c`. The script verifies the hash and denominators. Only the aggregated counts and roster are retained in this repository. [Pinned download](https://media.githubusercontent.com/media/StackExchange/Survey/9dd5c163b7ec09ce5503f711c37a99dbd80ff3c7/packages/archive/2026/survey_results_public.csv)
