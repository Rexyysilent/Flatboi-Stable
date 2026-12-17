"""Run a new matched two-arm comparison on Linux. Keep every output and report drift."""
from pathlib import Path
import argparse, json, os, subprocess, time, resource
from statistics import median
from verify import read, sha, need
from inputs import design, source

def run(app, input_dir, folder, reference):
    folder.mkdir(parents=True)
    env=os.environ.copy()
    env.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',
               OMP_DYNAMIC='FALSE',OMP_PROC_BIND='FALSE',OPENCV_FOR_THREADS_NUM='1',
               FLATBOI_HEAT_THREADS='4' if reference['mode']=='stable' else '1',
               PASTIX_NUM_THREADS='4',LC_ALL='C',TZ='UTC',WANDB_DISABLED='true')
    argv=[str(app),str(input_dir),'--output='+str(folder/'surface.tifxyz')]+reference['options']
    with (folder/'process.log').open('xb') as log:
        t=time.perf_counter()
        child=subprocess.Popen(argv,cwd=folder,stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            _,status,usage=os.wait4(child.pid,0)
            child.returncode=os.waitstatus_to_exitcode(status)
        except BaseException:
            child.kill()
            child.wait()
            raise
        elapsed=time.perf_counter()-t
    record=dict(argv=argv,returncode=child.returncode,seconds=elapsed,peak_kib=usage.ru_maxrss,
                binary_sha256=sha(app),cores=sorted(os.sched_getaffinity(0)))
    def save():
        (folder/'measurement.json').write_text(json.dumps(record,indent=2)+'\n')
    save()
    need(child.returncode==0,'process failed in '+str(folder))
    if reference['mode']=='stable':
        ep=json.loads((folder/'surface.tifxyz_endpoint.json').read_bytes())
        need(ep['method']=='stable_grid_lbfgs' and ep['strictly_converged'] and
             not ep['iteration_limit_accepted'] and ep['coverage_after_snap']=='passed'
             and ep['snap_min_signed_det']>0,'invalid Stable endpoint')
    outputs={k:sha(folder/k) for k in reference['outputs'] if k.endswith(('.tif','.png','_energies_flatboi.txt'))}
    need(len(outputs)==8,'unexpected artifact list')
    record['hashes']=outputs
    record['drift']=[k for k,v in outputs.items() if v!=reference['outputs'][k]]
    save()
    print(folder.name,round(elapsed,3),'s',usage.ru_maxrss,'KiB',record['drift'] or 'reference hashes match',flush=True)
    return record

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('build','data','output'):
        cli.add_argument(key,type=Path)
    cli.add_argument('--site',choices=design['selected'])
    args=cli.parse_args()
    need(len(os.sched_getaffinity(0))==4,'use taskset with four available logical CPUs')
    cases=[args.site] if args.site else design['selected']
    dirs={n:source(args.data,n) for n in cases}
    binaries={k:(args.build/(k+'-build/bin/flatboi')).resolve(strict=True) for k in ['slim','stable']}
    dest=args.output.resolve()
    dest.mkdir(parents=True,exist_ok=False)
    qa={(v['site'],v['mode']):v for v in read('measurements.json') if v['turn']=='qa'}
    ratios=[]
    drift=False
    for j,n in enumerate(cases):
        print(n,flush=True)
        med=[]
        for i in range(-1,4):
            pair={}
            order=['slim','stable'] if (i+j)%2==0 else ['stable','slim']
            for k in order:
                folder=dest/n/(('warm' if i<0 else 'r'+str(i))+'-'+k)
                pair[k]=run(binaries[k],dirs[n],folder,qa[n,k])
                drift |= bool(pair[k]['drift'])
            if i>=0:
                med.append(pair['slim']['seconds']/pair['stable']['seconds'])
        ratios.append(median(med))
    need(not drift,'Output drift. Review the preserved files and re-audit geometry before claiming a comparison.')
    print('New two-arm measurement, median paired ratio',median(ratios),'on',len(cases),'chart(s)')
if __name__=='__main__':
    main()
