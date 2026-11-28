# Private release operations

**Archived on November 27, 2026.** The private release queue is closed. Its last receipt records two Rank Raster releases and the earlier withdrawals. This branch retains the historical ZIPs for reproducibility. The [public release catalog](https://github.com/xdlbx/algorithms/releases) and the [current research index](https://github.com/xdlbx/algorithms#released-implementations) identify the versions available for use. [Final receipt](release-receipts/8aef98de9e5f396d6568c4cc1c8ae87d23045a05.json) · [Closure record](release-queue/PUBLIC-LAUNCH-CLOSED)

The procedure below documents how the private queue operated.

This branch runs GitHub Actions for reviewed changes to private releases. It compares the complete queue with the public-workload evidence verifier at the exact commit on main, checks the live registry and verifies annotated tag identities and ZIP digests. It records a receipt under `release-receipts/<main-sha>.json`.

## Repeated private research cycles

Extend the latest receipt with a new main revision. The queue must set `reconcile` to true and specify `commit`, `previous`, and the complete `retain` and `withdraw` maps from published tag to annotated Git object ID. The optional `add` map contains newly qualified versions. The active set after applying the plan must equal the verified set on main. Empty sets are valid.

For a new version, build and test the ZIP and consumer from the approved main revision, prepare the release notes and push a fresh annotated tag pointing at that revision. Place the flat ZIP in `release-queue/assets` and the matching Markdown notes in `release-queue/notes`. The entry in `add` contains its reviewed annotated object ID (`oid`), ZIP digest (`sha256`) and release `title`. A package returning after withdrawal needs a fresh version and tag. Versions already published retain their original source pin and bytes. A new build needs a new version. For Go, tag `sorting/demo/go/v0.1.2` takes flat asset `demo-go-v0.1.2.zip` and notes `demo-go-v0.1.2.md`.

The workflow preflights every release before a write and verifies each newly uploaded asset. Withdrawals check the previous release ID, asset name, checksum and annotation. The Git ref is deleted under a compare-and-delete lease. A retry of the same cycle accepts completed matching work. Receipts link to the previous cycle, retain the source and annotation for active tags and accumulate all retired names. An older receipt cannot be used to drop later history. The initial aggregate migration is archived in this branch’s Git history.

## Permanent cutoff at public launch

Before making the repository public, finish the last private queue, clear `release-queue/manifest.json`, and commit `release-queue/PUBLIC-LAUNCH-CLOSED` to this operations branch. Include the final receipt SHA and launch date in that marker. Verify the marker is on the remote branch **before** changing repository visibility. Preserve the operations and main branch history. The runner checks both current visibility and the marker’s Git history at every execution. It refuses further prelaunch operations even if the marker is later removed and the repository made private again. Following public launch, published releases, tags and assets remain immutable.

Run `python3 release-queue/test_operations.py -v` locally. The suite exercises withdrawal to zero, publication of a new version, another withdrawal, reruns, stale receipts, forbidden version reuse and the launch cutoff against disposable local Git remotes.
