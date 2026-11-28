using System.Diagnostics;
using System.Globalization;
using System.Runtime;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using Algorithms.Sorting;

namespace SortingStudy;

internal static class Worker
{
    private sealed record Sample<T>(T[] Input, T[] Expected);
    private sealed record Fixture(string Id, string Kind, int N, string InputHash, string ExpectedHash,
        string ExpectedRoute, (ulong Key, int Rank)[] Probes, Sample<ulong>? Keys, Sample<byte>? Records);
    private readonly record struct Timing(int Calls, long Ticks, long Bytes, ExactSlotRoute? Route);

    private static byte[] VerifiedFile(string path, string digest, int bytes)
    {
        byte[] raw = File.ReadAllBytes(path);
        if (raw.Length != bytes || !Convert.ToHexString(SHA256.HashData(raw)).Equals(digest, StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException($"Size or digest mismatch for {Path.GetFileName(path)}");
        return raw;
    }

    private static ulong[] Words(byte[] data)
    {
        if (!BitConverter.IsLittleEndian)
            throw new PlatformNotSupportedException("The study consumes little-endian uint64 fixtures");
        return MemoryMarshal.Cast<byte, ulong>(data.AsSpan()).ToArray();
    }

    private static Fixture ReadFixture(string line, string root)
    {
        string[] f = line.Split('\t');
        string id = f[0], kind = f[1];
        int n = int.Parse(f[2], CultureInfo.InvariantCulture);
        int bytes = checked(n * (kind == "keys" ? 8 : 100));
        byte[] input = VerifiedFile(Path.Combine(root, f[3]), f[5], bytes);
        byte[] expected = VerifiedFile(Path.Combine(root, f[4]), f[6], bytes);
        var probes = f[8].Split('|', StringSplitOptions.RemoveEmptyEntries)
            .Select(x => x.Split(':')).Select(p => (ulong.Parse(p[0]), int.Parse(p[1]))).ToArray();
        return kind switch
        {
            "keys" => new(id, kind, n, f[5], f[6], f[7], probes, new(Words(input), Words(expected)), null),
            "records" => new(id, kind, n, f[5], f[6], f[7], probes, null, new(input, expected)),
            _ => throw new InvalidDataException($"Unknown input kind for {id}")
        };
    }

    private static void CheckRanks(ulong[] keys, (ulong Key, int Rank)[] probes)
    {
        foreach (var (key, rank) in probes)
        {
            int lo = 0, hi = keys.Length;
            while (lo < hi)
            {
                int mid = lo + ((hi - lo) >> 1);
                if (keys[mid] < key) lo = mid + 1;
                else hi = mid;
            }
            if (lo != rank) throw new InvalidDataException("NASA partial-rank check disagrees");
        }
    }

    private static Timing Measure<T>(Sample<T> sample, Func<T[], ExactSlotRoute?> sort, Action<T[]>? audit,
        string expectedRoute, bool timed, string? save) where T : unmanaged, IEquatable<T>
    {
        int calls = 0;
        long ticks = 0, allocated = 0;
        ExactSlotRoute? route = null;
        do
        {
            T[] copy = (T[])sample.Input.Clone();
            long bytesBefore = GC.GetAllocatedBytesForCurrentThread();
            long before = Stopwatch.GetTimestamp();
            ExactSlotRoute? observed = sort(copy);
            long delta = Stopwatch.GetTimestamp() - before;
            allocated += GC.GetAllocatedBytesForCurrentThread() - bytesBefore;
            if (delta <= 0 || !copy.AsSpan().SequenceEqual(sample.Expected))
                throw new InvalidDataException("Clock or complete sorted output disagrees");
            if (observed.HasValue && expectedRoute.Length != 0 && observed.ToString() != expectedRoute)
                throw new InvalidDataException($"Expected route {expectedRoute}, saw {observed}");
            if (calls > 0 && route != observed) throw new InvalidDataException("Route changed on identical input");
            audit?.Invoke(copy);
            if (save != null && calls == 0)
            {
                using var output = File.Create(save);
                output.Write(MemoryMarshal.AsBytes(copy.AsSpan()));
            }
            route = observed;
            ticks += delta;
            calls++;
        } while (timed && calls < 16 && ticks < (Stopwatch.Frequency + 3999) / 4000);
        return new(calls, ticks, allocated, route);
    }

    private static void Warm(Dictionary<string, Func<ulong[], ExactSlotRoute?>> keys,
        Dictionary<string, Func<byte[], ExactSlotRoute?>> records)
    {
        var random = new Random(3301);
        for (int trial = 0; trial < 48; ++trial)
        {
            var values = new ulong[trial < 40 ? 512 : 4096];
            for (int i = 0; i < values.Length; ++i)
                values[i] = trial % 3 == 0 ? (ulong)random.Next(100) : ((ulong)random.NextInt64() ^ (1UL << 63));
            var want = values.Order().ToArray();
            foreach (var func in keys.Values)
            {
                var a = (ulong[])values.Clone();
                func(a);
                if (!a.SequenceEqual(want)) throw new InvalidDataException("Key warmup disagrees");
            }
            byte[] raw = new byte[(trial < 40 ? 128 : 1024) * 100];
            random.NextBytes(raw);
            var recordOrder = Enumerable.Range(0, raw.Length / 100).OrderBy(
                i => Convert.ToHexString(raw.AsSpan(i * 100, 10)), StringComparer.Ordinal);
            byte[] correct = recordOrder.SelectMany(i => raw.AsSpan(i * 100, 100).ToArray()).ToArray();
            foreach (var func in records.Values)
            {
                var a = (byte[])raw.Clone();
                func(a);
                if (!a.AsSpan().SequenceEqual(correct)) throw new InvalidDataException("Record warmup disagrees");
            }
        }
    }

    public static int Main(string[] args)
    {
        long entryMilliseconds = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        if (args.Length != 7) throw new ArgumentException("Expected job, fixture root, mode, worker, stamp, task and output directory");
        string job = args[0], root = args[1], mode = args[2], worker = args[3], task = args[5], output = args[6];
        long started = Stopwatch.GetTimestamp();
        var independent = SortControls.Methods();
        var keys = independent.ToDictionary(pair => pair.Key, pair => (Func<ulong[], ExactSlotRoute?>)(a =>
        {
            pair.Value(a);
            return null;
        }));
        keys.Add("exact", a => ExactSlotSort.SortWithRoute(a));
        var records = RecordSorts.Methods(independent);
        long registered = Stopwatch.GetTimestamp();
        Warm(keys, records);
        long warmed = Stopwatch.GetTimestamp();
        var cases = File.ReadLines(Path.Combine(job, "fixtures.tsv")).Select(row => ReadFixture(row, root)).ToDictionary(f => f.Id);
        long ready = Stopwatch.GetTimestamp();
        using var file = File.CreateText(Path.Combine(output, "observations.csv"));
        file.WriteLine("mode,worker,task,position,round,id,kind,n,method,calls,ticks,managed_bytes,route,input_sha256,output_sha256");
        int position = 0;
        foreach (string line in File.ReadLines(Path.Combine(job, "order.tsv")))
        {
            string[] row = line.Split('\t');
            int round = int.Parse(row[0]);
            Fixture f = cases[row[1]];
            string method = row[2];
            bool timed = task == "timing";
            Timing t;
            if (f.Keys is { } sample)
                t = Measure(sample, keys[method], f.Probes.Length == 0 ? null : a => CheckRanks(a, f.Probes),
                            f.ExpectedRoute, timed, null);
            else
                t = Measure(f.Records!, records[method], null, f.ExpectedRoute, timed,
                            method == "record-exact" && round == 1 ? Path.Combine(output, f.Id + ".sorted") : null);
            file.WriteLine(FormattableString.Invariant($"{mode},{worker},{task},{position++},{round},{f.Id},{f.Kind},{f.N},{method},{t.Calls},{t.Ticks},{t.Bytes},{t.Route?.ToString() ?? "Control"},{f.InputHash},{f.ExpectedHash}"));
        }
        var facts = new Dictionary<string, string>
        {
            ["runtime"] = RuntimeInformation.FrameworkDescription, ["version"] = Environment.Version.ToString(),
            ["dynamic_code"] = RuntimeFeature.IsDynamicCodeSupported.ToString(), ["arch"] = RuntimeInformation.ProcessArchitecture.ToString(),
            ["os"] = RuntimeInformation.OSDescription, ["server_gc"] = GCSettings.IsServerGC.ToString(),
            ["clock_hz"] = Stopwatch.Frequency.ToString(), ["startup_ms"] = (entryMilliseconds - long.Parse(args[4])).ToString(),
            ["registry_ticks"] = (registered - started).ToString(), ["warm_ticks"] = (warmed - registered).ToString(),
            ["fixture_ticks"] = (ready - warmed).ToString(), ["pid"] = Environment.ProcessId.ToString(),
            ["methods_keys"] = string.Join('|', keys.Keys.Order()), ["methods_records"] = string.Join('|', records.Keys.Order())
        };
        File.WriteAllLines(Path.Combine(output, "runtime.tsv"), facts.Select(kv => kv.Key + "\t" + kv.Value));
        return 0;
    }
}
