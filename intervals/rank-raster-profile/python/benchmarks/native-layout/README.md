# Verifying the Rust raster allocation and mask

The released Rust rank kernel normalizes each sorted timestamp to its distance from the first timestamp. It scatters the cumulative count at that offset **plus one**. If the input span is three and the bin width is four, the largest write is at slot four. A four-cell allocation would alias the first slot when the kernel applies its mask. The implementation allocates eight cells in that case. [Actual released Rust code](https://github.com/xdlbx/algorithms/blob/rank-raster-profile-rust-v0.1.0/intervals/rank-raster-profile/rust/src/lib.rs#L47)

The original Lean pipeline theorem assumed a rectangle wide enough to cover the data. Five additional theorems now derive that premise from the layout calculation. They prove that rounding `span + 2` up to a multiple of the bin width produces the smallest whole-row rectangle containing the final scatter address. Under the successful allocation guard, unsigned 64-bit subtraction and increment produce the mathematical index. Padding to a power of two and masking preserves each valid index. Composing that cover with the existing scatter-and-carry theorem gives the correct phase peak for sorted normalized timestamps. The theorem assumes sufficient power-of-two padding and successful checked allocation. Rust allocation, bounds-search code and machine-code generation have separate executable evidence. [Lean theorems and machine-word boundary case](../../../RankRasterProfile.lean)

With Rust 1.95.0 on macOS Arm64, **7,128 complete profiles** from the original v0.1.0 source matched an independent wide-integer physical-bin oracle. This exercised three timestamp bases, including dates near the maximum unsigned value, spans 0 through 32, widths 1 through 24, and three duplicate patterns. A fresh temporary build with one unit of padding removed was rejected. For keys `[0, 1]` and a width of one, it returned a peak of two. The oracle and the published release both returned one. [Executable oracle](oracle.rs) · [Tag-bound build and mutation check](verify.py)

To reproduce from the directory containing this file, run the following with the public Git tags available and Rust installed.

```sh
lean +leanprover/lean4:v4.36.0 -DwarningAsError=true ../../../RankRasterProfile.lean
python3 verify.py --rustc rustc
```

The original package and its release measurements retain their published identities. This result strengthens the correctness evidence for that existing implementation.
