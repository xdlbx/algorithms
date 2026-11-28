using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.Numerics;
using Algorithms.Sorting;

namespace SortingStudy;

/// <summary>Fixed 100-byte records, ordered by the first ten bytes and then original position.</summary>
internal static class RecordSorts
{
    private const int Size = 100;
    private const int KeyBytes = 10;

    public static Dictionary<string, Func<byte[], ExactSlotRoute?>> Methods(
        Dictionary<string, Action<ulong[]>> controls)
    {
        var methods = new Dictionary<string, Func<byte[], ExactSlotRoute?>>(StringComparer.Ordinal)
        {
            ["record-exact"] = records => SortPrefixes(records, keys => ExactSlotSort.SortWithRoute(keys), true),
            ["record-bcl-index"] = records => { SortIndices(records); return null; },
            ["record-byte-radix"] = records => { RadixIndices(records); return null; }
        };
        foreach (var (recordMethod, keyMethod) in new[] {
            ("record-array", "array-sort"), ("record-radix8", "radix8"), ("record-native-std", "native-std"),
            ("record-native-vqsort", "native-vqsort"), ("record-native-pbbs-serial", "native-pbbs-serial") })
        {
            var sort = controls[keyMethod];
            Func<ulong[], ExactSlotRoute?> apply = keys => { sort(keys); return null; };
            methods[recordMethod] = records => SortPrefixes(records, apply, false);
        }
        return methods;
    }

    private static int Count(byte[] records)
    {
        ArgumentNullException.ThrowIfNull(records);
        if (records.Length % Size != 0)
            throw new ArgumentException("Incomplete 100-byte record.", nameof(records));
        return records.Length / Size;
    }

    private static int CompareKey(byte[] records, int a, int b)
    {
        int order = records.AsSpan(a * Size, KeyBytes).SequenceCompareTo(records.AsSpan(b * Size, KeyBytes));
        return order != 0 ? order : a.CompareTo(b);
    }

    private static ExactSlotRoute? SortPrefixes(byte[] records, Func<ulong[], ExactSlotRoute?> sort, bool isCandidate)
    {
        int n = Count(records);
        if (n < 2) return isCandidate ? ExactSlotRoute.Trivial : null;

        int bits = 32 - BitOperations.LeadingZeroCount((uint)(n - 1));
        ulong mask = (1UL << bits) - 1;
        var order = GC.AllocateUninitializedArray<ulong>(n);
        for (int i = 0; i < n; i++)
        {
            ulong prefix = BinaryPrimitives.ReadUInt64BigEndian(records.AsSpan(i * Size, sizeof(ulong)));
            order[i] = (prefix & ~mask) | (uint)i;
        }

        ExactSlotRoute? route = sort(order);
        IComparer<ulong>? collisions = null;
        for (int start = 0; start < n;)
        {
            ulong group = order[start] >> bits;
            int stop = start + 1;
            while (stop < n && order[stop] >> bits == group) stop++;
            if (stop > start + 1)
            {
                collisions ??= Comparer<ulong>.Create((a, b) => CompareKey(records, (int)(a & mask), (int)(b & mask)));
                Array.Sort(order, start, stop - start, collisions);
            }
            start = stop;
        }

        var output = GC.AllocateUninitializedArray<byte>(records.Length);
        for (int i = 0; i < order.Length; i++)
            records.AsSpan((int)(order[i] & mask) * Size, Size).CopyTo(output.AsSpan(i * Size));
        output.CopyTo(records, 0);
        return route;
    }

    private static int[] Indices(int n)
    {
        var indices = GC.AllocateUninitializedArray<int>(n);
        for (int i = 0; i < n; i++) indices[i] = i;
        return indices;
    }

    private static void Gather(byte[] records, int[] order)
    {
        var output = GC.AllocateUninitializedArray<byte>(records.Length);
        for (int i = 0; i < order.Length; i++)
            records.AsSpan(order[i] * Size, Size).CopyTo(output.AsSpan(i * Size));
        output.CopyTo(records, 0);
    }

    private static void SortIndices(byte[] records)
    {
        int n = Count(records);
        if (n < 2) return;
        var order = Indices(n);
        Array.Sort(order, (a, b) => CompareKey(records, a, b));
        Gather(records, order);
    }

    private static void RadixIndices(byte[] records)
    {
        int n = Count(records);
        if (n < 2) return;
        var order = Indices(n);
        var buffer = GC.AllocateUninitializedArray<int>(n);
        Span<int> offsets = stackalloc int[256];
        // Starting in input order and scattering stably retains that order for equal ten-byte keys.
        for (int digit = KeyBytes - 1; digit >= 0; digit--)
        {
            offsets.Clear();
            foreach (int i in order) offsets[records[i * Size + digit]]++;
            int start = 0;
            for (int b = 0; b < offsets.Length; b++)
            {
                int count = offsets[b];
                offsets[b] = start;
                start += count;
            }
            foreach (int i in order)
                buffer[offsets[records[i * Size + digit]]++] = i;
            (order, buffer) = (buffer, order);
        }
        Gather(records, order);
    }
}
