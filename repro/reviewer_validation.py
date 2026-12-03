"""Local, code-only clone validation. Does not publish or imply data-sharing consent."""
from pathlib import Path
import argparse, json, os, subprocess, sys, time
from .common import ROOT, write_json
from .reviewer_release import candidate

def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--build',default='build/clone-validation')
    p.add_argument('--archive',required=True)
    a=p.parse_args();b=Path(a.build).resolve();b.mkdir(parents=True,exist_ok=True)
    candidate(b);source=b/'public-candidate';clone=b/'clone';rows=[]
    def call(label,args,cwd=clone,expected=0):
        started=time.monotonic();log=b/(label+'.log')
        with log.open('w') as stream:
            env=os.environ.copy();env.update(MPLBACKEND='Agg',MPLCONFIGDIR=str(b/'.matplotlib'),PIP_DISABLE_PIP_VERSION_CHECK='1')
            proc=subprocess.run(args,cwd=cwd,env=env,stdout=stream,stderr=subprocess.STDOUT)
        rows.append(dict(label=label,command=args,returncode=proc.returncode,expected=expected,pass_=proc.returncode==expected,seconds=round(time.monotonic()-started,3),log=log.name))
        write_json(b/'validation.json',dict(environment='clean code-only clone; existing pinned interpreter/R library, not a fresh package installation',public_data=False,commands=rows))
        print(label,proc.returncode,flush=True)
    call('git-init',['git','init'],source)
    call('git-add',['git','add','.'],source)
    call('git-commit',['git','-c','user.name=Local validation','-c','user.email=validation@localhost','-c','commit.gpgsign=false','commit','-m','Local code-only validation snapshot'],source)
    call('git-clone',['git','clone','--no-local',str(source),str(clone)],b)
    call('setup',['make','setup'])
    call('data-unavailable',['make','data'],expected=2)
    for target in ['reproduce','verify','figure-1','figure-2','figure-3','figure-4','supplementary','tables','train-srn','reproduce-all']:
        call('public-missing-'+target,['make',target],expected=2)
    call('data-authorized',['make','data','ARCHIVE='+str(Path(a.archive).resolve())])
    call('reproduce',['make','reproduce'])
    for target in ['verify','figure-1','figure-2','figure-3','figure-4','supplementary','tables']:
        call(target,['make',target],expected=2 if target in ['figure-1','figure-4','supplementary','tables'] else 0)
    for target in ['setup','data','reproduce','verify','figure-1','figure-2','figure-3','figure-4','supplementary','tables','train-srn','reproduce-all','export-archived','public-candidate']:
        call('inspect-'+target,['make',target,'DRY_RUN=--dry-run'])
    call('tests',['make','test'])
    call('archived-export-unavailable',['make','export-archived'],expected=2)
    call('candidate',['make','public-candidate'])
    return 0 if all(x['pass_'] for x in rows) else 1
if __name__=='__main__':raise SystemExit(main())
