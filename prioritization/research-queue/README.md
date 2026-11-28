# Research queue ranking

This program decides which research question to try next. It keeps an active experiment in place until someone records its outcome or explicitly changes its stage. When there is no active experiment, it selects the highest-ranked ready candidate. The live queue shows the current selection, primary sources, proposed experiments and completed studies. [Research queue](../../RESEARCH_QUEUE.md) · [Candidate ledger](candidates.json) · [Python implementation](python/rank.py)

## Run it

From the repository root, use Python 3.9 or later. All commands use the standard library.

```sh
python3 prioritization/research-queue/python/rank.py --next
python3 prioritization/research-queue/python/rank.py --write
python3 prioritization/research-queue/python/rank.py --check
python3 -B -m unittest discover -s prioritization/research-queue/python -p 'test_*.py'
```

`--next` prints the selected stage, immutable ID, title and score, separated by tabs. With an empty queue or only blocked and closed items, it prints `No active or ready candidates.` and exits successfully. It reads the ledger without changing any stage.

`--write` replaces the part of the queue page between the two `ranked-queue` comments. It preserves surrounding prose and skips a write when the page already matches. `--check` exits with 0 for a current display, 1 for a stale display and 2 for invalid data, missing markers or an unreadable input. Use `--ledger FILE` and `--page FILE` for a separate working copy.

## Ranking rule

Score reach, depth, likelihood and effort from 1 to 5. Reach measures how broadly the operation recurs. Depth measures the cost or severity for the people who encounter it. Likelihood expresses the strength of the evidence for improving on existing implementations. Effort estimates the work needed to reach a defensible decision. The ratings are ordinal judgments. A score of 20 carries no estimate of elapsed time saved or probability of success. [Rating anchors](../../RESEARCH_QUEUE.md#how-to-read-the-scores)

```text
impact = max(reach, depth)
score  = impact × likelihood
```

Sort ready candidates by higher score, then lower effort, then higher likelihood, then ascending ASCII ID. For example, a specialist pipeline with reach 1 and depth 5 scores as highly as a widespread operation with reach 5 and depth 1 when likelihood is equal. Both score 15 at likelihood 3. The category and original order in the JSON do not break ties.

## Updating and claiming work

1. Review demand, competing implementations, available data and effort when adding a candidate or when new evidence changes an estimate. Cite the primary sources and explain the ratings in the rationale. Record the review date and reason in the Git commit or an optional ledger field such as `reviewed_on`.
2. To claim work, start from the current shared Git revision and run `--next`. An `active` result identifies the existing work. For a `ready` result, change that candidate to `active` and record the claimant and date in the same change. Refresh the display, run `--check` and commit both files. Begin the experiment once the claim is on the shared branch. Concurrent claimants use a normal fast-forward update. If another claim lands first, read the new shared ledger and rerun `--next`.
3. Record the experiment’s result, including a loss, with its dated evidence. Change it to `closed` when complete or `blocked` when a dependency prevents work. Restore a blocked item to `ready` through an explicit review. Keep closed records and their IDs. Give a materially revised experiment a new ID and a link to the prior decision. Refresh the display after every edit. [Completed studies](../../RESEARCH_QUEUE.md#completed-studies) · [Versioned ledger history](https://github.com/xdlbx/algorithms/commits/main/prioritization/research-queue/candidates.json)

## Ledger format

The root JSON object contains a `candidates` array. Each candidate supplies these fields. Additional metadata can record ownership, dates, outcome links and follow-up relationships.

| Field | Meaning |
| --- | --- |
| `id` | Unique, permanent lowercase ASCII slug, with letters, digits and single hyphens between words. |
| `title`, `category` | Nonempty, printable single-line strings. Any research category is eligible. |
| `stage` | `active`, `ready`, `blocked` or `closed`. At most one candidate may be active. Only ready candidates appear in the ranked table. |
| `reach`, `depth`, `likelihood`, `effort` | Four integer ratings, each from 1 through 5. |
| `evidence` | A nonempty list of distinct, absolute HTTP or HTTPS URLs for primary evidence. Use percent-encoded URLs and internationalized domain names in their ASCII form. |
| `rationale` | Nonempty text explaining the judgment and its limitations. |

The checker validates the fields, bounds, URL structure and display. Reviewers assess whether the sources are primary, the ratings fit the evidence and the proposed experiment has a credible rival. Prior states and decisions remain available through their Git commit IDs.

The [Lean model](verification/QueueRank.lean) verifies that improving an estimate cannot lower the score, exchanging reach and depth preserves priority, tie-breaks preserve the highest score, and selection returns the maximal score of the ready list. It models the policy applied to the analyst’s estimates.
