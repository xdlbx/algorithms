#nullable enable
using System;
using System.Collections.Generic;
using System.IO;
using System.Numerics;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

namespace SortingStudy;

/// <summary>All entries accept the caller's array and leave all sorted keys in that array.</summary>
public static class SortControls
{
    private const int MaximumCounters = 4 * 1024 * 1024;
    private const int MaximumBitmapWords = 1024 * 1024;

    private static readonly Lazy<NativeMethods> SharedNative = new(() => new NativeMethods());

    public static Dictionary<string, Action<ulong[]>> Methods()
    {
        // Bind once during registry setup. Each invocation pins its actual array.
        var native = SharedNative.Value;
        return new(StringComparer.Ordinal)
        {
            ["array-sort"] = keys => Array.Sort(keys),
            ["span-sort"] = keys => keys.AsSpan().Sort(),
            ["radix8"] = keys => Radix(keys, 8),
            ["radix11"] = keys => Radix(keys, 11),
            ["count4n"] = keys => Distribution(keys, compressed: false, bitmap: false),
            ["bitmap"] = keys => Distribution(keys, compressed: false, bitmap: true),
            ["progression"] = Progression,
            ["gcd-bitmap"] = keys => Distribution(keys, compressed: true, bitmap: true),
            ["gcd-count"] = keys => Distribution(keys, compressed: true, bitmap: false),
            ["native-std"] = keys => native.Sort(1, keys),
            ["native-vqsort"] = keys => native.Sort(2, keys),
            ["native-pbbs-serial"] = keys => native.Sort(3, keys),
            ["native-pbbs-parallel1"] = keys => native.Sort(4, keys),
            ["sibling-one-spill"] = keys => native.Sort(5, keys)
        };
    }

    // Stable LSD radix. Skip constant digits, including constant high-order
    // digits on shifted subranges. Every scatter uses a cumulative offset LUT.
    private static void Radix(ulong[] keys, int bits)
    {
        if (keys.Length < 2) return;
        ulong first = keys[0], previous = first, variation = 0;
        bool ordered = true;
        foreach (ulong key in keys)
        {
            variation |= key ^ first;
            ordered &= previous <= key;
            previous = key;
        }
        if (ordered) return;
        int bins = 1 << bits;
        ulong mask = (ulong)(bins - 1);
        int highestBit = BitOperations.Log2(variation);
        var offsets = new int[bins];
        ulong[] input = keys;
        ulong[] output = GC.AllocateUninitializedArray<ulong>(keys.Length);
        for (int shift = 0; shift <= highestBit; shift += bits)
        {
            if (((variation >> shift) & mask) == 0) continue;
            Array.Clear(offsets);
            foreach (ulong key in input) ++offsets[(int)((key >> shift) & mask)];
            int next = 0;
            for (int digit = 0; digit < offsets.Length; ++digit)
            {
                int count = offsets[digit];
                offsets[digit] = next;
                next += count;
            }
            foreach (ulong key in input)
            {
                int digit = (int)((key >> shift) & mask);
                output[offsets[digit]++] = key;
            }
            (input, output) = (output, input);
        }
        if (!ReferenceEquals(input, keys)) input.CopyTo(keys, 0);
    }

    private static (ulong Lo, ulong Hi) Extrema(ulong[] keys)
    {
        ulong lo = keys[0], hi = lo;
        foreach (ulong key in keys)
        {
            lo = Math.Min(lo, key);
            hi = Math.Max(hi, key);
        }
        return (lo, hi);
    }

    private static ulong StepGcd(ulong[] keys, ulong lo, ulong span)
    {
        ulong g = span;
        foreach (ulong key in keys)
        {
            ulong delta = key - lo;
            if (BitOperations.IsPow2(g))
            {
                if ((delta & (g - 1)) == 0) continue;
                g = 1UL << BitOperations.TrailingZeroCount(delta);
            }
            else
            {
                ulong rem = delta % g;
                while (rem != 0) (g, rem) = (rem, g % rem);
            }
            if (g == 1) break;
        }
        return g;
    }

    // Same exact lattice-rank calculation as the archived C++ progression
    // control. The odd factor's inverse is modulo 2^64. Validation certifies
    // r*step <= span before an unchecked modular rank is used for progression.
    private readonly struct Lattice
    {
        private readonly int shift;
        private readonly ulong inverse;
        public readonly ulong LowMask;

        public Lattice(ulong step)
        {
            shift = BitOperations.TrailingZeroCount(step);
            LowMask = (1UL << shift) - 1;
            ulong odd = step >> shift;
            ulong inv = 1;
            for (int i = 0; i < 6; ++i) inv = unchecked(inv * (2UL - odd * inv));
            inverse = inv;
        }

        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        public ulong Rank(ulong delta) => unchecked((delta >> shift) * inverse);
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    private static bool Mark(ulong[] words, ulong rank)
    {
        int word = (int)(rank >> 6);
        ulong mask = 1UL << (int)(rank & 63);
        if ((words[word] & mask) != 0) return false;
        words[word] |= mask;
        return true;
    }

    private static void Progression(ulong[] keys)
    {
        if (keys.Length < 2) return;
        var (lo, hi) = Extrema(keys);
        ulong span = hi - lo;
        if (span == 0) return;
        ulong last = (ulong)(keys.Length - 1);
        ulong step = span / last;
        if (step == 0 || step * last != span) { Array.Sort(keys); return; }
        var lattice = new Lattice(step);
        // One bit per proposed rank, independent of the numerical span.
        var seen = new ulong[(keys.Length - 1) / 64 + 1];
        foreach (ulong key in keys)
        {
            ulong delta = key - lo;
            ulong rank = lattice.Rank(delta);
            if ((delta & lattice.LowMask) != 0 || rank > last || !Mark(seen, rank))
            {
                Array.Sort(keys);
                return;
            }
        }
        for (int i = 0; i < keys.Length; ++i) keys[i] = lo + (ulong)i * step;
    }

    private static void Distribution(ulong[] keys, bool compressed, bool bitmap)
    {
        if (keys.Length < 2) return;
        var (lo, hi) = Extrema(keys);
        ulong span = hi - lo;
        if (span == 0) return;
        ulong step = compressed ? StepGcd(keys, lo, span) : 1;
        ulong last = step == 1 ? span : span / step;
        var lattice = new Lattice(step);
        if (bitmap)
        {
            ulong lastWord = last >> 6;
            if (lastWord >= (ulong)Math.Min(keys.Length, MaximumBitmapWords))
            {
                Array.Sort(keys);
                return;
            }
            var words = new ulong[(int)lastWord + 1];
            foreach (ulong key in keys)
            {
                ulong rank = step == 1 ? key - lo : lattice.Rank(key - lo);
                if (!Mark(words, rank))
                {
                    Array.Sort(keys);
                    return;
                }
            }
            int dst = 0;
            for (int word = 0; word < words.Length; ++word)
            {
                ulong bits = words[word];
                while (bits != 0)
                {
                    ulong rank = ((ulong)word << 6) + (ulong)BitOperations.TrailingZeroCount(bits);
                    keys[dst++] = lo + rank * step;
                    bits &= bits - 1;
                }
            }
            return;
        }

        if (last >= Math.Min((ulong)MaximumCounters, 4UL * (ulong)keys.Length))
        {
            Array.Sort(keys);
            return;
        }
        var counts = new uint[(int)last + 1];
        if (step == 1)
            foreach (ulong key in keys) ++counts[(int)(key - lo)];
        else
            foreach (ulong key in keys) ++counts[(int)lattice.Rank(key - lo)];
        int start = 0;
        for (int rank = 0; rank < counts.Length; ++rank)
        {
            int count = (int)counts[rank]; // bounded by the length of a managed array
            if (count == 0) continue;
            ulong key = lo + (ulong)rank * step;
            if (count == 1) keys[start] = key;
            else keys.AsSpan(start, count).Fill(key);
            start += count;
        }
    }

    private sealed unsafe class NativeMethods
    {
        private readonly delegate* unmanaged[Cdecl]<uint, ulong*, nuint, int> invoke;

        public NativeMethods()
        {
            string? path = Environment.GetEnvironmentVariable("CSHARP_SORT_NATIVE");
            path ??= Path.Combine(AppContext.BaseDirectory, OperatingSystem.IsMacOS()
                ? "libcsharp_sort_controls.dylib" : "libcsharp_sort_controls.so");
            nint library = NativeLibrary.Load(path);
            invoke = (delegate* unmanaged[Cdecl]<uint, ulong*, nuint, int>)
                NativeLibrary.GetExport(library, "csharp_sort_native");
        }

        public void Sort(uint mode, ulong[] keys)
        {
            fixed (ulong* data = keys)
            {
                int code = invoke(mode, data, (nuint)keys.Length);
                if (code != 0) throw new InvalidOperationException($"Native sort mode {mode} returned {code}.");
            }
        }
    }
}
