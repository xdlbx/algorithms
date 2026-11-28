using Algorithms.Sorting;
using System.Buffers.Binary;
using System.Numerics;
using SortingStudy;
using Xunit;

namespace SortingStudyTests;

public sealed class NativeControlsFactAttribute : FactAttribute
{
    public NativeControlsFactAttribute()
    {
        if (string.IsNullOrEmpty(Environment.GetEnvironmentVariable("CSHARP_SORT_NATIVE")))
            Skip = "Set CSHARP_SORT_NATIVE to the study library to test actual native implementations.";
    }
}

public class RecordTests
{
    const int Size = 100;
    static readonly string[] Controls = ["array-sort", "radix8", "native-std", "native-vqsort", "native-pbbs-serial"];
    static Dictionary<string, Func<byte[], ExactSlotRoute?>> StandIns() =>
        RecordSorts.Methods(Controls.ToDictionary(k => k, _ => (Action<ulong[]>)(keys => Array.Sort(keys))));

    static byte[] Make(int n, Func<int, (ulong, ushort)> key)
    {
        var data = new byte[n * Size];
        new Random(0x671c).NextBytes(data); // Independent payload bytes.
        for (int i = 0; i < n; i++)
        {
            var span = data.AsSpan(i * Size, Size);
            var (prefix, tail) = key(i);
            BinaryPrimitives.WriteUInt64BigEndian(span, prefix);
            BinaryPrimitives.WriteUInt16BigEndian(span[8..], tail);
            BinaryPrimitives.WriteInt32LittleEndian(span[10..], i);
        }
        return data;
    }

    // A ten-byte unsigned big integer supplies a separate key representation.
    // Each dictionary bucket keeps original positions in insertion order.
    static byte[] Expected(byte[] records)
    {
        var bins = new SortedDictionary<BigInteger, List<int>>();
        for (int offset = 0; offset < records.Length; offset += Size)
        {
            var key = new BigInteger(records.AsSpan(offset, 10), isUnsigned: true, isBigEndian: true);
            if (!bins.TryGetValue(key, out var matches)) bins.Add(key, matches = []);
            matches.Add(offset);
        }
        var result = new byte[records.Length];
        int position = 0;
        foreach (var matches in bins.Values)
            foreach (int source in matches)
            {
                Buffer.BlockCopy(records, source, result, position, Size);
                position += Size;
            }
        return result;
    }

    static void Check(Dictionary<string, Func<byte[], ExactSlotRoute?>> methods, byte[] input,
                      ExactSlotRoute? expectedCandidate = null)
    {
        var expected = Expected(input);
        Assert.Equal(8, methods.Count);
        foreach (var (name, sort) in methods)
        {
            byte[] actual = (byte[])input.Clone();
            var route = sort(actual);
            if (name == "record-exact")
            {
                Assert.NotNull(route);
                if (expectedCandidate.HasValue) Assert.Equal(expectedCandidate.Value, route.Value);
            }
            else Assert.Null(route);
            Assert.True(expected.AsSpan().SequenceEqual(actual), $"Incorrect complete record stream: {name}");
        }
    }

    [Fact]
    public void TrivialAndInvalidBufferLengths()
    {
        var methods = StandIns();
        Check(methods, [], ExactSlotRoute.Trivial);
        Check(methods, Make(1, _ => (ulong.MaxValue, ushort.MaxValue)), ExactSlotRoute.Trivial);
        foreach (var sort in methods.Values)
        {
            Assert.Throws<ArgumentNullException>(() => sort(null!));
            foreach (int length in new[] { 1, 99, 101, 199 })
            {
                var bytes = Enumerable.Repeat((byte)31, length).ToArray();
                Assert.Throws<ArgumentException>(() => sort(bytes));
                Assert.All(bytes, b => Assert.Equal((byte)31, b));
            }
        }
    }

    [Fact]
    public void CollidingPrefixesAreRefinedUsingAllTenBytesAndOriginalIndex()
    {
        var methods = StandIns();
        var data = Make(41, i => (0xf000000000000003, (ushort)((i * 27913) % 11)));
        // Fully duplicate record, and many equal-key distinct-payload records.
        Buffer.BlockCopy(data, 0, data, 11 * Size, Size);
        Check(methods, data, ExactSlotRoute.Placed);
        // Distinguish seventh/eighth key bytes even when some of their low bits
        // were discarded to accommodate source positions.
        Check(methods, Make(257, i => ((1UL << 63) + (ulong)(257 - i), (ushort)(i % 4))));
        Check(methods, Make(3, i => (new ulong[] { 0, ulong.MaxValue, 1UL << 63 }[i], 0)),
              ExactSlotRoute.RangeFallback);
        Check(methods, Make(4, i => (new ulong[] { 0, 0, 1UL << 62, 3UL << 62 }[i], 0)),
              ExactSlotRoute.CollisionFallback);
    }

    [Fact]
    public void BigFixturePreservesEveryPayloadAndEqualKeyOrder()
    {
        var data = Make(65_537, i => (((ulong)(i % 128) << 56) | (uint)(i % 13), (ushort)(i % 5)));
        Check(StandIns(), data);
    }

    [NativeControlsFact]
    public void RealNativeAndManagedComparatorsPreserveFullRecords()
    {
        var methods = RecordSorts.Methods(SortControls.Methods());
        Check(methods, Make(8193, i => ((ulong)(i % 17) << 57, (ushort)((16413 * i) % 379))));
        Check(methods, Make(285, i => (ulong.MaxValue, (ushort)(i % 5))), ExactSlotRoute.Placed);
    }
}
