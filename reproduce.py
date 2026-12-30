"""Full replay from public pinned inputs or an offline directory."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parent
def run(*args):
    subprocess.run([sys.executable,'-B',*map(str,args)],cwd=root,check=True)

def reproduce(data,logs):
    with tempfile.TemporaryDirectory() as scratch:
        tmp=Path(scratch)
        dest=tmp/'results'
        ext=tmp/'tables'
        if not data:
            data=tmp/'download'
            run('replication/fetch_inputs.py','--data',data)
        d=data/'divemt.tsv'
        q=data/'qe4pe.csv'
        run('src/replay.py','--source',d,'--output',dest)
        run('replication/check.py','--divemt',d,'--qe4pe',q,'--out',ext)
        run('replication/clocks.py','--out',ext,'--qe4pe',q,*(['--logs',logs] if logs else []))
        run('replication/verify.py','--out',ext)
        run('src/margin.py','--external',ext,'--results',dest)
        expected={p.name:p.read_bytes()for p in (root/'results').iterdir() if not p.name.startswith('.')}
        actual={p.name:p.read_bytes()for p in dest.iterdir()}
        if len(expected)!=7 or expected!=actual:
            raise ValueError('Main results differ: '+str([n for n in set(actual)|set(expected) if actual.get(n)!=expected.get(n)]))
        print('Verified all seven main result files and eleven replication tables')
        run('-m','unittest','discover','-s','tests')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--data',type=Path)
    p.add_argument('--logs',type=Path)
    a=p.parse_args()
    reproduce(a.data.resolve() if a.data else None,a.logs.resolve() if a.logs else None)
