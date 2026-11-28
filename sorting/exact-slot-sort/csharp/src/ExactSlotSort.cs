using System.Numerics;

namespace Algorithms.Sorting;

/// <summary>The branch used to finish an in-place Exact Slot Sort.</summary>
public enum ExactSlotRoute
{
    /// <summary>The input already had fewer than two elements.</summary>
    Trivial,
    /// <summary>Every key occupied one distinct predicted slot.</summary>
    Placed,
    /// <summary>The endpoint predicted a different number of slots than keys.</summary>
    RangeFallback,
    /// <summary>Two keys landed in the same slot.</summary>
    CollisionFallback
}

/// <summary>Sorts unsigned 64-bit keys in ascending order.</summary>
public static class ExactSlotSort
{
    /// <summary>Sorts the original array and reports whether scattering placed every key.</summary>
    /// <returns>True only for <see cref="ExactSlotRoute.Placed"/>.</returns>
    public static bool Sort(ulong[] values) => SortWithRoute(values) == ExactSlotRoute.Placed;

    /// <summary>Sorts the original array and returns the placement or fallback route.</summary>
    /// <exception cref="ArgumentNullException">The array is null.</exception>
    public static ExactSlotRoute SortWithRoute(ulong[] values)
    {
        ArgumentNullException.ThrowIfNull(values);
        int n = values.Length;
        if (n < 2)
            return ExactSlotRoute.Trivial;

        ulong lo = values[0];
        ulong hi = lo;
        foreach (ulong value in values.AsSpan(1))
        {
            lo = Math.Min(lo, value);
            hi = Math.Max(hi, value);
        }

        // Dividing by n >= 2 makes shift at most 63 even across the full UInt64 domain.
        int shift = 64 - BitOperations.LeadingZeroCount((hi - lo) / (ulong)n);
        ulong firstBin = lo >> shift;
        if ((hi >> shift) - firstBin != (ulong)(n - 1))
        {
            Array.Sort(values);
            return ExactSlotRoute.RangeFallback;
        }

        var occupied = new bool[n];
        var placed = GC.AllocateUninitializedArray<ulong>(n);
        foreach (ulong value in values)
        {
            // The endpoint check bounds all slots in [0,n); the input remains intact on failure.
            int slot = (int)((value >> shift) - firstBin);
            if (occupied[slot])
            {
                Array.Sort(values);
                return ExactSlotRoute.CollisionFallback;
            }
            occupied[slot] = true;
            placed[slot] = value;
        }
        placed.AsSpan().CopyTo(values);
        return ExactSlotRoute.Placed;
    }
}
