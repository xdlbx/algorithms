# Upstream histogram challenge and confirmation gate

Keep the striped candidate at the January source revision, `55944913a61f324d52cfb4d5c9717ef9295e2d2c`. Compare against Zstandard 1.5.7 at `f8745da6ff1ad1e7bab384bd1f9d742439278e99`. Use the original `HIST_countFast_wksp` for both a single packed byte stream and 32 KiB packed blocks. On Arm64 use NEON saturating narrowing with a count of original uint32 values above 255. Other targets use scalar packing. Subtract those spills from byte-bin 255 to recover the true count of 255. Collect and select the original uint32 tail when a rank requires it.

Charge all packing, overflow recovery, memory allocation, binding calls, and output work. The candidate and existing six controls use their unchanged source. Check every output against numeric sort and test zero, 255, 256, UINT32_MAX, repeated and unordered ranks, and vector and block boundaries. The memory ceiling remains 128 MiB. Treat the repeated January panel as exploratory because the prior discovery measurements motivated this challenge.

Run two fresh serial workers and use the original nine rounds, five calls and fastest-control rule with both upstream adapters included. Use fixed seeds 681021 and 91037 for January and 51593 and 130091 for July. If January still meets the 10% gate and wins every hour in both workers, preserve the same candidate and full control set for the eight July hours. Check both gzip and extracted array hashes before July timing. Apply the same gate separately to July. Platform replication and package tests are separate release requirements.

[Original screen](PROTOCOL.md) · [Pinned upstream histogram implementation](https://github.com/facebook/zstd/blob/f8745da6ff1ad1e7bab384bd1f9d742439278e99/lib/compress/hist.c)
