using System.Reflection;
using Algorithms.Sorting;

var version = typeof(ExactSlotSort).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?
    .InformationalVersion.Split('+')[0];
if (version != "0.1.0-research.1") throw new Exception($"Unexpected packaged version: {version}");

void Verify(ulong[] input, ulong[] expected, ExactSlotRoute route)
{
    var simple = (ulong[])input.Clone();
    if (ExactSlotSort.SortWithRoute(input) != route || !input.SequenceEqual(expected) ||
        ExactSlotSort.Sort(simple) != (route == ExactSlotRoute.Placed) || !simple.SequenceEqual(expected))
        throw new Exception($"Packaged sort failed for {route}.");
}

Verify([], [], ExactSlotRoute.Trivial);
Verify([ulong.MaxValue, 0], [0, ulong.MaxValue], ExactSlotRoute.Placed);
Verify([4, 1, 2], [1, 2, 4], ExactSlotRoute.Placed);
Verify([2, 1, 2, 4], [1, 2, 2, 4], ExactSlotRoute.CollisionFallback);
Verify([99, 0, 0], [0, 0, 99], ExactSlotRoute.RangeFallback);
Console.WriteLine($"Consumed Algorithms.Sorting.ExactSlotSort {version}; both public APIs passed.");
