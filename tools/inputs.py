"""Locate the six inputs or fetch the exact public objects after opt-in."""
import argparse, urllib.request, urllib.parse
from pathlib import Path
from verify import read, sha, need
BASE='https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/'
design=read('design.json')
def source(root, name, fetch=False):
    prefix=design['paths'][name]
    dest=Path(root)/name/Path(prefix).name
    files=next(t['source'] for t in design['census'] if t['name']==name)
    need(set(files)=={'meta.json','x.tif','y.tif','z.tif'},'unexpected object list')
    for k,digest in files.items():
        p=dest/k
        if fetch and not p.exists():
            dest.mkdir(parents=True,exist_ok=True)
            url=BASE+urllib.parse.quote(prefix+k)
            with urllib.request.urlopen(url,timeout=90) as response:
                data=response.read(8_000_001)
            import hashlib
            need(len(data)<=8_000_000 and hashlib.sha256(data).hexdigest()==digest,'unexpected data at '+url)
            with p.open('xb') as f:
                f.write(data)
        need(p.is_file() and sha(p)==digest,'missing or changed input '+str(p))
    need({f.name for f in dest.iterdir()}==set(files),'unexpected extra input in '+str(dest))
    return dest.resolve()

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory',type=Path)
    cli.add_argument('--fetch',action='store_true',help='retrieve missing files under the source data terms')
    cli.add_argument('--site',choices=design['selected'])
    args=cli.parse_args()
    for name in ([args.site] if args.site else design['selected']):
        print(source(args.directory,name,args.fetch))
