"""Offline accounting. No network, solver or CT data are used."""
import hashlib, json, csv, argparse
from pathlib import Path
from statistics import median
ROOT = Path(__file__).resolve().parents[1]
E = ROOT/'evidence'
PATCH = ROOT/'flatboi-stable-v1.patch'
PIN = '659e2fadb836d44063ed831d85517154ec852f11'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def need(ok, what):
    if not ok:
        raise ValueError(what)

def read(name):
    return json.loads((E/name).read_bytes())

def patch(tree=None):
    m = read('patch-stable-v1.json')
    need(m['base']==PIN and len(m['files'])==24 and sha(PATCH)==m['sha256'], 'patch identity')
    blocks = PATCH.read_bytes().split(b'diff --git ')[1:]
    names = set()
    for b in blocks:
        name = b.splitlines()[0].split(b' b/')[1].decode()
        names.add(name)
        if tree is not None:
            need(sha(tree/name)==m['files'][name], name)
        if b'--- /dev/null\n' in b:
            need(b.count(b'\n@@ ')==1, 'unexpected new file layout')
            data = b''.join(x[1:] for x in b.split(b'\n@@ ',1)[1].splitlines(True)[1:] if x.startswith(b'+'))
            need(hashlib.sha256(data).hexdigest()==m['files'][name], name)
    need(names == set(m['files']), 'patch file inventory')
    v=read('release-stable-v1-verified.json')
    pairs=read('release-control-hashes.json')
    need(v['changes']==sha(PATCH) and len(v['checks'])==2 and len(pairs)==4,'clean release')
    for i,c in enumerate(v['checks']):
        a,b=pairs[i*2:i*2+2]
        need(a['case']==b['case']==c['case'] and a['status']==b['status']==0 and
             a['executable_sha256']==v['app'] and len(c['sha256'])==9,'release control')
        for k,h in c['sha256'].items():
            need(a['outputs'][k]==b['outputs'][k]==h,k)
    need('11 test case(s) passed' in (E/'assembly.txt').read_text(),'assembly')
    print('PASS  Stable patch, 24 paths, clean-build records and 18 output hashes')

def results():
    d=read('design.json')
    rows=read('measurements.json')
    census={t['name']:t for t in d['census']}
    def pick(prefix):
        eligible=sorted((t['vertices'],n) for n,t in census.items() if n.startswith(prefix) and t['vertices']<=200000)
        need(len(eligible)==9, 'selection pool')
        return [eligible[i][1] for i in (0,4,8)]
    names=[n for pair in zip(pick('PHercParis4-'),pick('PHerc1667-')) for n in pair]
    need(names==d['selected'] and len(census)==35 and len(rows)==120,'census or denominator')
    modes=['slim','pn','swift','stable']
    turns=['qa','r0','r1','r2','r3']
    index={}
    bad=[]
    for i,n in enumerate(names):
        for j,r in enumerate(turns):
            for offset in (0,1,3,2):
                k=modes[(i+j-1+offset)%4]
                v=rows[len(index)]
                key=(n,r,k)
                need((v['site'],v['turn'],v['mode'])==key and key not in index, 'order')
                index[key]=v
                need(v['status']==0 and v['wall_s']>0 and v['peak_rss_kb']>0 and
                     v['allowed_cores']==[0,1,2,3] and v['executable_sha256']==d['binary_sha256'][k] and
                     v['surface']==census[n]['source'],str(key))
                th=v['threads']
                need(th['PASTIX_NUM_THREADS']=='4' and all(th[t+'_NUM_THREADS']=='1' for t in ('OMP','OPENBLAS','MKL'))
                     and th.get('FLATBOI_HEAT_THREADS','1')==('4' if k in ('stable','swift') else '1'),'thread count')
                hashes=v['outputs']
                files=['surface.tifxyz/'+c+'.tif' for c in 'xyz']+[s for s in hashes if s.endswith('.png')]
                q=index[n,'qa',k]
                need(len(files)==7 and all(hashes[s]==q['outputs'][s] for s in files)
                     and v['energy']==q['energy'] and v['final_energy']==q['final_energy'],'output drift')
                if r!='qa':
                    continue
                a=v['qa']
                need(a['stride']==1 and a['subpixel']==256 and a['support']==[census[n][s] for s in ('vertices','faces')]
                     and a['coarse_topology_identical'] and a['output_topology_order_verified']
                     and not a['omitted_faces'] and not a['unassigned_vertices'] and a['energy_final_abs_error']<1e-7,'support')
                for stage in ['solver','float32','snap']:
                    g=a[stage]
                    if g['flat'] or g['negative'] or not g['no_positive_area_overlap'] or g['area_closure_relative']>=1e-9:
                        bad.append((n,k,stage))
                if k in ('stable','swift'):
                    ep=v['endpoint']
                    need(ep['strictly_converged'] and not ep['iteration_limit_accepted'],'strict stop')
                    if k=='stable':
                        need(ep['coverage_after_snap']=='passed' and ep['snap_min_signed_det']>0,'snap guard')
    need(bad==[('PHerc1667-10','pn',s) for s in ('solver','float32','snap')], f'geometry exceptions {bad}')
    print('PASS  24 QA runs and 96 timed runs. One Newton control failed geometry on PHerc1667-10.')
    out=[]
    for n in names:
        a,b=[[index[n,t,k] for t in turns[1:]] for k in ('slim','stable')]
        qa,qb=[index[n,'qa',k]['qa'] for k in ('slim','stable')]
        need(qb['energy']<qa['energy'] and all(y['final_energy']<=x['final_energy']+1e-8 for x,y in zip(a,b)),n)
        wall=lambda group: median(z['wall_s'] for z in group)
        rss=lambda group: median(z['peak_rss_kb'] for z in group)/1024
        out.append(dict(chart=n,vertices=census[n]['vertices'],slim_s=wall(a),stable_s=wall(b),
             speedup=median(x['wall_s']/y['wall_s'] for x,y in zip(a,b)),slim_MiB=rss(a),stable_MiB=rss(b),
             rss_fraction=rss(b)/rss(a),slim_energy=qa['energy'],stable_energy=qb['energy'],
             slim_max_stretch=qa['stretch']['max'],stable_max_stretch=qb['stretch']['max']))
    return out

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--tree',type=Path,help='also verify all 24 files in a patched Villa checkout')
    cli.add_argument('--csv',type=Path,help='write a new summary CSV, refusing overwrite')
    args=cli.parse_args()
    patch(args.tree)
    stats=results()
    for s in stats:
        print('{chart:17s} {slim_s:6.2f} s -> {stable_s:5.2f} s   {speedup:5.2f}x'.format(**s))
    factor=median(s['speedup'] for s in stats)
    memory=1-median(s['rss_fraction'] for s in stats)
    need(round(factor,4)==7.7512 and round(memory,4)==.7739,'headline mismatch')
    print(f'Median paired speedup {factor:.4f}x | median peak RSS reduction {memory:.2%}')
    if args.csv:
        with args.csv.open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=stats[0])
            w.writeheader()
            w.writerows(stats)
