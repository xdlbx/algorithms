"""Compare two constant-dictionary shortcuts on already observed January data."""
import argparse
import csv
import random
import time

from run import DISCOVERY, QUERIES, file_digest, pa, pc, pq, Path
from dictionary_count import (_addresses, _check_values, _library, count_accepted,
                              count_raw_direct)


def one_slot(column, accepted):
    if len(column.dictionary) != 1:
        return count_accepted(column, accepted, mode="vector")
    if not (column.is_cpu and column.type.index_type == pa.int32() and column.type.value_type == pa.int64()):
        raise TypeError("expected a valid CPU dictionary<int32,int64> array")
    _check_values(accepted)
    value = column.dictionary[0].as_py()
    return len(column) - column.null_count if value is not None and value in accepted else 0


def all_slots(column, accepted):
    if not (column.is_cpu and column.type.index_type == pa.int32() and column.type.value_type == pa.int64()):
        raise TypeError("expected a valid CPU dictionary<int32,int64> array")
    _check_values(accepted)
    wanted = set(accepted)
    lut = bytes(v is not None and v in wanted for v in column.dictionary.to_pylist())
    positives = lut.count(b"\x01")
    if positives == 0:
        return 0
    if positives == len(lut):
        return len(column) - column.null_count
    indices = column.indices
    data, valid = _addresses(indices)
    return _library().count_dictionary(data, valid, indices.offset, len(indices),
                                       lut.ljust(16, b"\0"), len(lut), 1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    p.add_argument("directory", type=Path)
    p.add_argument("worker", type=int, choices=(1, 2))
    args = p.parse_args()
    if file_digest(args.file) != DISCOVERY:
        p.error("unexpected January file")
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    raw = pq.read_table(args.file, columns=["payment_type"], use_threads=False).column(0).combine_chunks()
    n = min(65536, len(raw) // 3)
    rng = random.Random(67108 + args.worker)
    rows = []
    for loc, off in zip(("head", "middle", "tail"), (0, (len(raw) - n) // 2, len(raw) - n)):
        sub = raw.slice(off, n)
        col = pc.dictionary_encode(sub)
        for group, q in QUERIES.items():
            expected = sum(v in q for v in sub.to_pylist() if v is not None)
            methods = {"adaptive": lambda: count_accepted(col, q),
                       "vector": lambda: count_accepted(col, q, mode="vector"),
                       "one_slot": lambda: one_slot(col, q), "all_slots": lambda: all_slots(col, q),
                       "raw_adaptive": lambda: count_accepted(sub, q),
                       "raw_direct": lambda: count_raw_direct(sub, q),
                       "encode_only": lambda: pc.dictionary_encode(sub)}
            def check(name, value):
                if name == "encode_only":
                    assert value.equals(col)
                else:
                    assert value == expected
            for name, method in methods.items():
                check(name, method())
            for iteration in range(13):
                order = list(methods)
                rng.shuffle(order)
                for index, name in enumerate(order):
                    fn = methods[name]
                    begin = time.perf_counter_ns()
                    result = fn()
                    elapsed = time.perf_counter_ns() - begin
                    check(name, result)
                    del result
                    rows.append((args.worker, loc, group, iteration, index, name, expected, elapsed))
    args.directory.mkdir(exist_ok=True, parents=True)
    with (args.directory / f"diagnostic-{args.worker}.csv").open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow("worker slice group round position method count elapsed_ns".split())
        writer.writerows(rows)


if __name__ == "__main__":
    main()
