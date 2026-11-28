# Private release operations

The default branch contains algorithm classes and independently versioned language sources. This branch runs GitHub Actions on explicitly queued publishing changes. It verifies that the repository is private and that each submitted artifact matches a qualified language in the tagged source.

Prepare and validate each ZIP with the checked-in build, verification and consumer scripts on the default branch. Push its annotated language tag without moving any published version. Queue the code commit, version-scoped ZIPs, expected hashes and release notes in release-queue. Select only the newly qualified or updated tags; every queued tag must point at the supplied main commit. The migration option is reserved for a complete replacement of the prelaunch aggregate versions. After publishing, the job checks the server-side asset hash and writes a receipt under release-receipts. A rerun accepts an existing matching asset and fails on discrepancies.
