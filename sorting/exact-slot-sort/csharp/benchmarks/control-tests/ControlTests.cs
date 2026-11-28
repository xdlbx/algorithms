#if SORT_CONTROL_TEST
using System;
using System.Collections.Generic;
using System.Linq;
using SortingStudy;

internal static class ControlTests
{
    private static readonly Dictionary<string, Action<ulong[]>> Methods = SortControls.Methods();
    private static long keysChecked;
    private static int fixtures;
    private static int millionFixtures;

    private static void Check(string name, ulong[] source)
    {
        ulong[] expected = (ulong[])source.Clone();
        Array.Sort(expected);
        foreach (var (method, sort) in Methods)
        {
            ulong[] actual = (ulong[])source.Clone();
            sort(actual);
            if (!actual.AsSpan().SequenceEqual(expected))
                throw new InvalidOperationException($"{method} disagrees on {name}, {source.Length} keys");
        }
        ++fixtures;
        if (source.Length >= 1_000_000) ++millionFixtures;
        keysChecked += (long)source.Length * Methods.Count;
    }

    private static void Enumerate(ulong[] source, int i)
    {
        if (i == source.Length) { Check("exhaustive", source); return; }
        foreach (ulong key in new[] { 0UL, 1UL, 7UL, ulong.MaxValue })
        {
            source[i] = key;
            Enumerate(source, i+1);
        }
    }

    private static ulong Next(ref ulong seed)
    {
        ulong z = unchecked(seed += 0x9e3779b97f4a7c15UL);
        z = unchecked((z ^ (z >> 30)) * 0xbf58476d1ce4e5b9UL);
        z = unchecked((z ^ (z >> 27)) * 0x94d049bb133111ebUL);
        return z ^ (z >> 31);
    }

    private static void Shuffle(ulong[] array, ref ulong seed)
    {
        for (int i = array.Length-1; i > 0; --i)
        {
            int j = (int)(Next(ref seed) % (ulong)(i+1));
            (array[i], array[j]) = (array[j], array[i]);
        }
    }

    public static void Main()
    {
        if (Methods.Count != 14) throw new InvalidOperationException("unexpected method inventory");
        for (int n=0; n<=5; ++n) Enumerate(new ulong[n], 0);
        Check("serial pass parity", [6657,6087]);
        Check("duplicate hides missing progression rank", [9, 0, 3, 3]);
        Check("fractional odd-step rank", [18, 12, 5, 0]);
        Check("max odd modular step", [ulong.MaxValue, 0]);
        Check("even modular step", [ulong.MaxValue-1, 0, (ulong.MaxValue-1)/2]);
        Check("constant digit bytes", [0xff00330000000012,0xff00330011000000,0xff00330000000011]);
        ulong seed = 0x19c55eed;
        foreach (int n in new[] {31, 65, 257, 4096, 65537, 131073, 1_000_000})
        {
            ulong[] x = new ulong[n];
            for (int i=0; i<n; ++i) x[i] = Next(ref seed);
            Check("random uint64", x);
            for (int i=0; i<n; ++i) x[i] = ulong.MaxValue - Next(ref seed) % (ulong)(n/3+1);
            Check("dense duplicates near ceiling", x);
            ulong step = 1_000_003;
            for (int i=0; i<n; ++i) x[i] = ulong.MaxValue - (ulong)i*step;
            Shuffle(x, ref seed);
            Check("shuffled large-base lattice", x);
            x[1] = x[0];
            Check("duplicate in large lattice", x);
            x[2]--;
            Check("perturbed lattice", x);
        }
        // Exercise both sides of the actual allocation caps. At this n, 4*n
        // counters and n bitmap words are exactly the configured limits.
        const int capN = 1_048_576;
        foreach (ulong high in new ulong[] {4_194_303, 4_194_304, 67_108_863, 67_108_864})
        {
            ulong[] edge = new ulong[capN];
            for (int i=0; i<capN-1; ++i) edge[i] = ((ulong)i * high) / (capN-1);
            edge[1] = 1; // Preserve GCD 1 even for regular interior spacing.
            edge[^1] = high;
            Shuffle(edge, ref seed);
            Check("allocated range at hard cap", edge);
        }
        foreach (ulong boundary in new ulong[] {63UL, 64, 65, 2_047, 2_048, 2_049,
                                           4_194_303, 4_194_304, 67_108_863, 67_108_864, ulong.MaxValue})
            Check("allocation bounds and extrema", [boundary, 0, boundary/2, 3, 5, 7]);
        Console.WriteLine($"{Methods.Count} controls; {fixtures} complete fixtures; " +
                          $"{millionFixtures} million-key fixtures; {keysChecked:N0} checked output keys");
    }
}
#endif
