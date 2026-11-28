using Algorithms.Sorting;
using System.Buffers.Binary;
using System.Numerics;
using Xunit;
using Sorter = Algorithms.Sorting.ExactSlotSort;

namespace Algorithms.SortingTests;

public class SortTests
{
    // Red-black tree enumeration supplies sorted values without calling either sorter.
    static ulong[] TreeOrder(ulong[] input)
    {
        var counts = new SortedDictionary<ulong, int>();
        foreach (ulong value in input)
            counts[value] = counts.GetValueOrDefault(value) + 1;
        return counts.SelectMany(kv => Enumerable.Repeat(kv.Key, kv.Value)).ToArray();
    }

    // Derive the cell width using unbounded arithmetic, then inspect sorted cells.
    // This route oracle does not use leading-zero counts, shifts or a placement table.
    static ExactSlotRoute ExpectedRoute(ulong[] sorted)
    {
        if (sorted.Length < 2) return ExactSlotRoute.Trivial;
        BigInteger scale = 1;
        BigInteger span = (BigInteger)sorted[^1] - sorted[0];
        while (scale * sorted.Length <= span) scale *= 2;
        BigInteger previous = sorted[0] / scale;
        if ((BigInteger)sorted[^1] / scale - previous != sorted.Length - 1)
            return ExactSlotRoute.RangeFallback;
        foreach (ulong value in sorted.AsSpan(1))
        {
            BigInteger cell = value / scale;
            if (cell == previous) return ExactSlotRoute.CollisionFallback;
            previous = cell;
        }
        return ExactSlotRoute.Placed;
    }

    static void Verify(ulong[] input, ExactSlotRoute? prescribed = null)
    {
        var expected = TreeOrder(input);
        var route = ExpectedRoute(expected);
        if (prescribed is not null) Assert.Equal(prescribed.Value, route);
        var detailed = (ulong[])input.Clone();
        var simple = (ulong[])input.Clone();
        Assert.Equal(route, Sorter.SortWithRoute(detailed));
        Assert.Equal(route == ExactSlotRoute.Placed, Sorter.Sort(simple));
        Assert.Equal(expected, detailed);
        Assert.Equal(expected, simple);
    }

    [Fact]
    public void TrivialAndAllFallbacksHaveDistinctOutcomes()
    {
        Verify([], ExactSlotRoute.Trivial);
        Verify([ulong.MaxValue], ExactSlotRoute.Trivial);
        Verify([4, 2, 1], ExactSlotRoute.Placed); // Absolute dyadic cells 0,1,2.
        Verify([7, 7], ExactSlotRoute.RangeFallback);
        Verify([2, 0, 2, 3], ExactSlotRoute.CollisionFallback);
        Verify([0, 1, 3, 2, 6, 5, 5, 7], ExactSlotRoute.CollisionFallback);
        Verify([ulong.MaxValue, 0], ExactSlotRoute.Placed); // Shift 63.
        ulong sign = 1UL << 63;
        Verify([sign + 1, sign - 1, sign, sign - 2], ExactSlotRoute.Placed);
        Verify([ulong.MaxValue, ulong.MaxValue - 2, ulong.MaxValue - 1], ExactSlotRoute.Placed);
        Verify([0, sign, sign - 1, ulong.MaxValue, 1, ulong.MaxValue - 1]);
    }

    [Fact]
    public void RejectsNullWithoutConflatingItWithAnEmptyArray()
    {
        Assert.Throws<ArgumentNullException>(() => Sorter.SortWithRoute(null!));
        Assert.Throws<ArgumentNullException>(() => Sorter.Sort(null!));
    }

    [Fact]
    public void EverySmallWordSequenceAndItsHighUnsignedTranslation()
    {
        for (int n = 0; n <= 6; n++)
        {
            int count = 1 << (2 * n);
            for (int packed = 0; packed < count; packed++)
            {
                var values = new ulong[n];
                for (int i = 0; i < n; i++) values[i] = (ulong)((packed >> (2 * i)) & 3);
                Verify(values);
                for (int i = 0; i < n; i++) values[i] += ulong.MaxValue - 3;
                Verify(values);
            }
        }
    }

    [Fact]
    public void SeededFullWordsAndPatternedInputsAtLengthBoundaries()
    {
        var rng = new Random(0x513c);
        foreach (int n in new[] { 2, 3, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65,
                                  127, 128, 129, 255, 256, 257, 1023, 1024, 1025 })
        {
            var words = new ulong[n];
            byte[] encoded = new byte[8 * n];
            rng.NextBytes(encoded);
            for (int i = 0; i < n; i++)
                words[i] = BinaryPrimitives.ReadUInt64LittleEndian(encoded.AsSpan(8 * i));
            Verify(words);
            Array.Reverse(words);
            Verify(words);
            for (int i = 0; i < n; i++)
                words[i] = (ulong)(n - 1 - i) * 16 + (ulong)((i % 13) + 1);
            Verify(words);
            for (int i = 0; i < n; i++)
                words[i] = i % 5 == 0 ? (ulong)rng.Next(n) : ulong.MaxValue;
            Verify(words);
            for (int i = 0; i < n; i++) words[i] = (ulong)Math.Min(i, n - 1 - i);
            Verify(words);
        }
    }

    [Fact]
    public void InterpretsBytesAsUnsignedWordsIndependentOfInputEncoding()
    {
        ulong[] original = [ulong.MaxValue, 0x0102030405060708, 1UL << 63, 5, (1UL << 63) - 1, 0];
        foreach (bool little in new[] { true, false })
        {
            var decoded = new ulong[original.Length];
            var bytes = new byte[9];
            for (int i = 0; i < original.Length; i++)
            {
                var unaligned = bytes.AsSpan(1, 8);
                if (little) BinaryPrimitives.WriteUInt64LittleEndian(unaligned, original[i]);
                else BinaryPrimitives.WriteUInt64BigEndian(unaligned, original[i]);
                decoded[i] = little ? BinaryPrimitives.ReadUInt64LittleEndian(unaligned)
                                    : BinaryPrimitives.ReadUInt64BigEndian(unaligned);
            }
            Verify(decoded);
        }
    }

    [Theory]
    [InlineData(ExactSlotRoute.Placed)]
    [InlineData(ExactSlotRoute.RangeFallback)]
    [InlineData(ExactSlotRoute.CollisionFallback)]
    public void MillionElementFullOutput(ExactSlotRoute expected)
    {
        const int n = 1 << 20;
        var values = new ulong[n];
        const ulong origin = 1UL << 63;
        for (int i = 0; i < n; i++)
            values[i] = origin + (ulong)(n - i - 1);
        if (expected == ExactSlotRoute.RangeFallback) values[0] += 319;
        if (expected == ExactSlotRoute.CollisionFallback) values[n - 2] = origin;
        var simple = (ulong[])values.Clone();
        Assert.Equal(expected, Sorter.SortWithRoute(values));
        Assert.Equal(expected == ExactSlotRoute.Placed, Sorter.Sort(simple));
        for (int i = 0; i < n; i++)
        {
            ulong answer = origin + (ulong)i;
            if (expected == ExactSlotRoute.RangeFallback && i == n - 1) answer += 319;
            if (expected == ExactSlotRoute.CollisionFallback && i == 1) answer = origin;
            if (values[i] != answer || simple[i] != answer)
                Assert.Fail($"Wrong sorted UInt64 at index {i} on route {expected}.");
        }
    }
}
