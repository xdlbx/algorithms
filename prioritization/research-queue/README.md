# Research queue ranking

This tool selects the next six-hour experiment. The opening table shows the rank, score, effort and practical use of each idea. Follow a row for a worked example and test plan, or expand the ratings to see the evidence behind the order. [Ranked queue](../../RESEARCH_QUEUE.md) · [Candidate ledger](candidates.json) · [Python implementation](python/rank.py)

## Run it

Run from the repository root with Python 3.9 or later. The standard library is sufficient.

```sh
python3 prioritization/research-queue/python/rank.py --next
python3 prioritization/research-queue/python/rank.py --write
python3 prioritization/research-queue/python/rank.py --check
python3 -B -m unittest discover -s prioritization/research-queue/python -p 'test_*.py'
```

| Option | Result |
|---|---|
| `--next` | Prints stage, ID, title and score, separated by tabs. If nothing is eligible it prints `No active or ready candidates.` and exits successfully. Reading the selection leaves the ledger intact. |
| `--write` | Updates the queue page between the two `ranked-queue` comments only when the display has changed. |
| `--check` | Exits with 0 for a current page, 1 for a stale page and 2 for invalid data, missing markers or an unreadable input. |

Use `--ledger FILE` and `--page FILE` for a separate working copy.

## Ranking rule

Rate each input from 1 to 5. Reach captures how widely a problem recurs, depth what it costs each user, likelihood the evidence for beating the strongest rival, and effort the work needed to decide. [Rating examples](../../RESEARCH_QUEUE.md#how-to-read-the-scores)

```text
impact = max(reach, depth)
score  = impact × likelihood
```

Sort ready candidates by higher score, lower effort, higher likelihood, then ascending ASCII ID. For example, a specialist bottleneck with depth 5 and a widespread task with reach 5 both score 15 at likelihood 3.

## Updating and claiming work

1. **Research and rerank.** Start each run with the [queue review](../../RESEARCH_QUEUE.md#start-of-run-queue-review). Maintain at least 25 active and ready entries. Give each the practical problem, an example with an exact answer, a public workload, the strongest applicable comparison, and a falsifiable hypothesis. Use the candidate ID for the anchor. Cite primary sources and record the date and reason for rating changes. Regenerate and check the ranking before selecting work.
2. **Claim.** From the shared revision, run `--next`. Continue an active study. For a ready study, mark it active and record the claimant and date. Run `--write` and `--check`, commit the ledger and page together, then fast-forward the shared branch before starting. If another claim lands first, update and rerun `--next`.
3. **Close or block.** Record dated evidence for every outcome. Keep closed IDs, review blocked work before marking it ready, and give a materially changed experiment a new ID linked to the prior decision. Refresh the display after each edit. [Completed studies](../../RESEARCH_QUEUE.md#completed-studies) · [Ledger history](https://github.com/xdlbx/algorithms/commits/main/prioritization/research-queue/candidates.json)

## Ledger format

Version 2 stores these fields in a `candidates` array. The catalog's `minimum_runnable` setting makes selection and display checks reject a ledger below the required number of active and ready entries. Optional metadata records owners, dates, outcomes and follow-ups. Unversioned and version 1 ledgers retain their original ranking and display.

| Field | Meaning |
| --- | --- |
| `id` | Unique, permanent lowercase ASCII slug, with letters, digits and single hyphens between words. |
| `title`, `category` | Nonempty, printable single-line strings. Any research category is eligible. |
| `application` | One sentence for the decision table. A matching plan anchor makes the text a link. |
| `stage` | `active`, `ready`, `blocked` or `closed`. At most one study is active. It has its own unranked row. Otherwise rank 1 is next. |
| `reach`, `depth`, `likelihood`, `effort` | Four integer ratings, each from 1 through 5. |
| `evidence` | A nonempty list of distinct, absolute HTTP or HTTPS URLs for primary evidence. Use percent-encoded URLs and internationalized domain names in their ASCII form. |
| `rationale` | Nonempty text explaining the judgment and its limitations. |

The checker validates fields, bounds, URLs and the display. Reviewers assess source quality, ratings and competitors. Historical decisions are available by Git commit ID.

Lean verifies that higher estimates cannot lower the score, exchanging reach and depth preserves priority, and selection and its tie-breaks return a highest-scoring ready item. [Lean model](verification/QueueRank.lean)
