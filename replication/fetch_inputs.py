"""Fetch two pinned public inputs to a local directory. No account required."""
import argparse
import csv
import hashlib
from pathlib import Path
import time
import urllib.request

def download(row,folder):
    dest=folder/row['name']
    if not dest.exists():
        for attempt in range(3):
            try:
                with urllib.request.urlopen(row['url'],timeout=150) as response:
                    data=response.read()
                if hashlib.sha256(data).hexdigest()!=row['sha256']:
                    raise OSError('Unexpected response hash')
                break
            except OSError:
                if attempt==2:raise
                time.sleep(attempt+2)
        with dest.open('xb')as out: out.write(data)
    if hashlib.sha256(dest.read_bytes()).hexdigest()!=row['sha256']:
        raise ValueError('Mismatched existing file '+dest.name)
    print('Verified',dest.name)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--data',required=True,type=Path)
    args=parser.parse_args()
    args.data.mkdir(exist_ok=True,parents=True)
    with open(Path(__file__).resolve().parent/'sources.csv',newline='')as f:
        for row in csv.DictReader(f):
            if row['name'] in {'divemt.tsv','qe4pe.csv'}:download(row,args.data)
