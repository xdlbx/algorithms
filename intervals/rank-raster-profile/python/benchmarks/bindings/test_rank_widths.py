"""Exercise the 16-bit/32-bit native counter boundary on ordinary and packed inputs."""
from array import array
from pathlib import Path
import sys
from controls import methods
from test_controls import oracle

def main(library):
    panel=methods(str(Path(library).resolve()),True,True)
    names=[n for n in panel if n.startswith(('native-','numpy-')) or n in ('pure-rank','pure-histogram')]
    for length in (65534,65535,65536,65537):
        xs=[(i//32)*2+(1<<63) for i in range(length)]
        for width in (16,17):
            expected=oracle(xs,width)
            for data in (xs,array('Q',xs)):
                for name in names:
                    if panel[name](data,width)!=expected:
                        raise AssertionError((name,length,width))
    print('Dense counter boundary passed for n=65534..65537, both widths and representations.')
if __name__=='__main__':main(sys.argv[1])
