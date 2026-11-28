"""Check public loader errors and a C ABI buffer edge, outside the uint64 sequence corpus."""
import csv
import ctypes
from pathlib import Path
import sys


def check(repo,lib):
    sys.path.insert(0,str(repo/"sorting/mean-width-pair-sort/python"))
    from mean_width_pair_sort_native import NativeMeanWidthPairSort
    sorter=NativeMeanWidthPairSort.load(lib)
    writer=csv.writer(sys.stdout,lineterminator="\n")
    for name,inp,want in (("negative",[9,-1,0],OverflowError),("above_uint64",[9,2**64,0],OverflowError),
                          ("float",[9,1.5,0],TypeError),("none",[9,None,0],TypeError),
                          ("wrong_container",(3,2),TypeError)):
        before=inp[:] if isinstance(inp,list) else inp
        try:
            sorter.sort_in_place(inp)
        except want as exc:
            if inp!=before:raise ValueError("partially mutated invalid input")
            writer.writerow(("python",name,type(exc).__name__,"pass"))
        else:raise ValueError("invalid input accepted")
    dll=ctypes.CDLL(str(lib))
    entry=dll.mwps_sort_u64_v1;entry.argtypes=(ctypes.c_void_p,ctypes.c_size_t);entry.restype=ctypes.c_int
    version=dll.mwps_abi_version;version.argtypes=();version.restype=ctypes.c_uint32
    if version()!=1:raise ValueError("wrong library ABI")
    vals=(ctypes.c_uint64*5)(2**64-1,2,0,2,1)
    # Offset a byte from naturally aligned storage, as permitted by ABI 1.
    buffer=ctypes.create_string_buffer(ctypes.sizeof(vals)+1)
    ptr=ctypes.addressof(buffer)+1
    ctypes.memmove(ptr,ctypes.addressof(vals),ctypes.sizeof(vals))
    cases=(("null_empty",lambda:entry(None,0),0),("null_nonempty",lambda:entry(None,1),-1),
           ("impossible_length",lambda:entry(ptr,ctypes.c_size_t(-1).value),-1),
           ("unaligned_buffer",lambda:entry(ptr,5),3))
    for name,fn,want in cases:
        observed=fn()
        if observed!=want:raise ValueError((name,observed))
        current=list((ctypes.c_uint64*5).from_buffer_copy(ctypes.string_at(ptr,ctypes.sizeof(vals))))
        expected=sorted(vals) if name=="unaligned_buffer" else list(vals)
        if current!=expected:raise ValueError((name,current))
        writer.writerow(("c-abi",name,observed,"pass"))


if __name__=="__main__":
    check(*(Path(s) for s in sys.argv[1:]))
