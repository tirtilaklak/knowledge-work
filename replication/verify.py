"""Compare every reproduced CSV against the recorded outputs."""
import argparse,csv,hashlib
from pathlib import Path

def verify(expected,actual):
    reference={p.name:p for p in expected.glob('*.csv')}
    found={p.name:p for p in actual.glob('*.csv')}
    if len(reference)!=11 or reference.keys()!=found.keys():
        raise ValueError('unexpected table inventory')
    for n in sorted(reference):
        if reference[n].read_bytes()!=found[n].read_bytes():
            raise ValueError('table differs '+n)
    print('Verified',len(reference),'tables')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args()
    verify(Path(__file__).resolve().parent/'tables',args.out)
