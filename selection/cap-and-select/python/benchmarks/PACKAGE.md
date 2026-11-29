# Python package qualification

The published 0.1.0 wheel used **16.4% less median time** on Apple M1 Pro in both workers. It won all eight reused July hours in each worker and passed all six native consumer jobs. [Installed-call timings](results/final-wheel/summary.csv) · [Native job receipts](results/final-wheel/native-platforms.json) · [Release audit](../../../../prioritization/research-queue/audits/2026-11-29-cap-and-select-release.md)

## Prerelease checks and reproduction

The package candidate wraps the exact native source frozen for Wikimedia confirmation. Its installed `select_native` entry uses the same ctypes signatures as the timed research call. The NumPy implementation remains available as `select_counts`. The wheel check verifies the original kernel's SHA-256, builds a wheel from the source distribution, checks the running architecture, installs using an isolated virtual environment and runs the public consumer tests. [Source identity](https://github.com/xdlbx/algorithms/blob/55944913a61f324d52cfb4d5c9717ef9295e2d2c/selection/cap-and-select/python/native.cpp) · [Native jobs](https://github.com/xdlbx/algorithms/actions/workflows/cap-and-select-python.yml)

The six free GitHub-hosted cells cover Linux, Windows and macOS on x64 and Arm64 with CPython 3.12. Native test results apply to correctness and installation. Apple M1 Pro is the only measured performance target in the study. To check timing through the package entry point, compare the same frozen July arrays to the same Zstandard controls on the original machine. Repeat the established two-worker and per-hour 10% screen for the packaged call. Treat this as a package reattestation on previously used held-out data.

The locally built Arm64 wheel passed its clean-install consumer tests. The installed call used 0.83891 and 0.83860 of the fastest control's time at the paired medians, with eight wins per worker. [Local wheel identity](results/wheel-timings/local-wheel.json) · [Paired summary](results/wheel-timings/summary.csv)

All six native CI jobs passed at `4ff507205a8486bc5647384a3aafe182c71528f1`. The first Windows runs exposed a checkout line-ending change before compilation. The corrected run uses an explicit LF attribute so the kernel byte hash matches the benchmark source on every host. [Native run and logs](https://github.com/xdlbx/algorithms/actions/runs/46259993237) · [Job and build digests](results/wheel-timings/native-platforms.json)

To reproduce the reattestation, install the wheel in a clean virtual environment with NumPy 2.3.5, then use the [frozen July inputs and control libraries](README.md#upstream-challenge-and-held-out-confirmation). From the fixture directory, with `B` pointing to this directory, run the two workers serially.

```sh
mkdir -p wheel-timings
for worker in A B; do
  python -IB "$B/reattest.py" --lib ./cap.dylib --upstream ./challenger.dylib \
    --arrays july-arrays --worker "$worker" --output "wheel-timings/$worker.csv"
done
python -B "$B/replay_challenge.py" wheel-timings > wheel-timings/summary.csv
```
