"""Reviewer interface. Scientific calculations stay in preserved R/Python producers."""
from __future__ import annotations
import argparse,json,os,sys,shutil,tarfile,urllib.request,importlib.metadata,time,tempfile
from pathlib import Path
from .common import ROOT,ReproductionError,read_json,write_json,sha256,run

STAGES={
 'human':dict(sources=['analysis/human/preprocessing.Rmd','analysis/controls/prolific/preprocessing.Rmd','analysis/human/data_cleaning.Rmd','analysis/controls/prolific/data_cleaning.Rmd','analysis/human/analysis_cleaned_data.Rmd','analysis/human/human_state_space_corrected.Rmd','repro/human_window.py'],inputs=['data/human'],outputs=['analyses/human-behavior','analyses/human-models','figures/human','figures/human-behavior'],seconds='~1–3 minutes; point fits; no human uncertainty outputs'),
 'inference':dict(sources=['analysis/srn/analysis_parameter_sweeps_revised.Rmd','analysis/srn/robustness_statistics.R'],inputs=['data/simulations/parameter_sweeps'],outputs=['analyses/srn-inference','figures/inference'],seconds='~40 seconds'),
 'srn-statistics':dict(sources=['analysis/srn/analysis_SRN.Rmd'],inputs=['data/simulations/srn'],outputs=['analyses/srn-statistics','figures/srn-statistics'],seconds='~70 seconds'),
 'srn-models':dict(sources=['analysis/srn/state-space_SRN.Rmd'],inputs=['data/simulations/srn'],outputs=['analyses/srn-state-space','figures/srn-models'],seconds='~10–12 minutes measured locally; original 200 bootstrap replicates')}
COMMANDS={'reproduce':list(STAGES),'reproduce-all':list(STAGES),'figure-1':[],'figure-2':['inference'],'figure-3':['srn-statistics'],'figure-4':['human','srn-models'],'supplementary':list(STAGES),'tables':['human','srn-models'],'train-srn':[],'setup':[],'data':[],'verify':[],'inspect':[],'export-archived':[],'public-candidate':[]}

def manifest():return read_json(ROOT/'config/release_manifest.json')
def plan(command):
 result=dict(command=command,manifest='config/release_manifest.json',stages={s:STAGES[s] for s in COMMANDS[command]},configuration='config/study.json',environments=manifest()['environments'],limitations=manifest()['limitations'],training=command in ['train-srn','reproduce-all'],archived_export=command=='export-archived',data_manifest='config/data_archives.json')
 if result['training']:
  result['training_dependencies']=dict(sources=['scripts/run_parameter_landscape.py','repro/train.py','srn/config.py','srn/training.py','srn/sweeps.py','srn/metrics.py'],inputs=[d['input'] for d in read_json(ROOT/'config/study.json')['srn_datasets']],outputs='BUILD/simulations/data/simulations/',configuration='config/study.json; original srn/config.py and sweep defaults')
 if result['archived_export']:result['image_sources']=read_json(ROOT/'config/figure_assets.json')
 return result

def setup(b):
 from packaging.requirements import Requirement
 bad=[];packages={}
 for line in (ROOT/'environments/python-candidate.txt').read_text().splitlines():
  if not line or line.startswith('#'):continue
  req=Requirement(line)
  if req.marker and not req.marker.evaluate():continue
  try:version=importlib.metadata.version(req.name)
  except importlib.metadata.PackageNotFoundError:version='missing'
  packages[req.name]=version
  if version=='missing' or not req.specifier.contains(version):bad.append(req.name)
 rscript=b/'check-environment.R'
 rscript.write_text('''if(getRversion()!="4.4.1")stop("R 4.4.1 required")
p<-read.csv("'''+str(ROOT/'environments/R-candidate-packages.csv')+'''")
bad<-vapply(seq_len(nrow(p)),function(i)tryCatch(as.character(packageVersion(p$Package[i]))!=as.character(package_version(p$Version[i])),error=function(e)TRUE),logical(1))
writeLines(capture.output(sessionInfo()),"'''+str(b/'R-session.txt')+'''")
if(any(bad))stop(paste("Missing/mismatched R packages:",paste(p$Package[bad],collapse=", ")))
''')
 r=run(['Rscript','--vanilla',rscript],b,'setup-R',check=False)
 write_json(b/'setup.json',dict(python=sys.version,packages=packages,python_version_ok=sys.version_info[:3]==(3,11,8),mismatches=bad,R=r))
 if bad or sys.version_info[:3]!=(3,11,8) or r['returncode']:raise ReproductionError('Environment validation failed; see setup.json. Restore the pinned environments; no packages were upgraded.')

def dataset_digest(root,paths):
 import hashlib
 h=hashlib.sha256()
 for path in paths:
  p=root/path
  if not p.exists():return None
  h.update(path.encode());h.update(sha256(p).encode())
 return h.hexdigest()

def installed_archive_path(relative,spec):
 name=relative.as_posix()
 for old,new in spec['archive'].get('path_mapping',{}).items():
  if name.startswith(old):name=new+name[len(old):];break
 result=Path(name)
 if result.is_absolute() or '..' in result.parts or not result.parts or result.parts[0]!='data':raise ReproductionError('Unsafe installed archive path')
 return result

def data(b,archive=None):
 spec=read_json(ROOT/'config/data_archives.json')
 if archive:
  archive=Path(archive).resolve()
  if sha256(archive)!=spec['archive']['sha256']:raise ReproductionError('Input archive checksum mismatch')
  staging=Path(tempfile.mkdtemp(prefix='data-staging-',dir=b))
  with tarfile.open(archive,'r:gz') as t:
   for m in t.getmembers():
    target=(staging/m.name).resolve()
    relative=str(target.relative_to(staging.resolve())) if target.is_relative_to(staging.resolve()) else ''
    allowed=relative.startswith(('data/',*spec['archive'].get('path_mapping',{})))
    if not target.is_relative_to(staging.resolve()) or not m.isfile() or not allowed:raise ReproductionError('Unsafe archive member')
   t.extractall(staging,filter='data')
  for p in staging.rglob('*'):
   if p.is_file():
    dest=ROOT/installed_archive_path(p.relative_to(staging),spec)
    if dest.exists() and sha256(dest)!=sha256(p):raise ReproductionError('Existing scientific input differs; refusing overwrite: '+str(dest.relative_to(ROOT)))
  for p in staging.rglob('*'):
   if p.is_file():
    dest=ROOT/installed_archive_path(p.relative_to(staging),spec);dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():shutil.copy2(p,dest)
  shutil.rmtree(staging)
 checks=[]
 for group in spec['datasets']:
  # Digest sorted file contents and relative filenames without exposing private names.
  paths=sorted(str(p.relative_to(ROOT)) for pattern in group['patterns'] for p in ROOT.glob(pattern) if p.is_file())
  actual=dataset_digest(ROOT,paths) if len(paths)==group['files'] else None
  checks.append(dict(dataset=group['id'],pass_=actual==group['tree_sha256'],files=len(paths)))
 write_json(b/'data-verification.json',checks)
 if not all(c['pass_'] for c in checks) and not archive and spec['archive'].get('url'):
  url=spec['archive']['url']
  if not url.startswith('https://'):raise ReproductionError('Only configured HTTPS public archives are accepted')
  downloaded=b/spec['archive']['name']
  with urllib.request.urlopen(url) as src, downloaded.open('wb') as dst:shutil.copyfileobj(src,dst)
  return data(b,downloaded)
 if not all(c['pass_'] for c in checks):raise ReproductionError('Input files are missing or differ from their checksums. No public download URL is configured. Supply the input bundle with --archive; see config/data_archives.json.')
 print('Installed inputs match versioned dataset digests.')

def stage_signature(name,input_root=ROOT):
 signature={p:sha256(ROOT/p) for p in STAGES[name]['sources']}
 signature['training_input_root']=str(input_root)
 signature['configuration']=sha256(ROOT/'config/study.json');signature['manifest']=sha256(ROOT/'config/release_manifest.json')
 for parent in STAGES[name]['inputs']:
  for p in sorted((input_root/parent if parent.startswith('data/simulations/') else ROOT/parent).rglob('*.csv')):signature[str(p.relative_to(input_root if parent.startswith('data/simulations/') else ROOT))]=sha256(p)
 return signature

def stage(b,name,input_root=ROOT):
 # A successful receipt alone is insufficient: verify dependencies and outputs.
 signature=stage_signature(name,input_root)
 receipt=b/'receipts'/(name+'.json')
 if receipt.exists():
  old=read_json(receipt)
  if old['inputs']==signature and all((b/p).exists() and sha256(b/p)==h for p,h in old['outputs'].items()):
   if name=='inference':
    inference_plots(b,input_root)
    for path in (b/'figures/inference').rglob('*'):
     if path.is_file():old['outputs'][str(path.relative_to(b))]=sha256(path)
    write_json(receipt,old)
   print(name+': verified cached computation');return
  raise ReproductionError('Changed inputs/output in existing stage; use a fresh BUILD: '+name)
 started=time.monotonic()
 if name=='human':human(b)
 elif name=='inference':
  inference(b,input_root);inference_plots(b,input_root)
 else:
  from .r_runner import prepare_script,preserve_plots
  w=b/'work'/name
  for base in ['data/simulations/srn']:
   for p in (input_root/base).rglob('*.csv'):
    d=w/p.relative_to(input_root);d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,d)
  source=ROOT/STAGES[name]['sources'][0]
  script=prepare_script(source,w,b/'scripts'/(name+'.R'))
  run(['Rscript','--vanilla',script],b,name,cwd=w)
  target=b/'analyses'/('srn-statistics' if name=='srn-statistics' else 'srn-state-space')
  shutil.copytree(w/'reproduction_exports',target,dirs_exist_ok=True)
  preserve_plots(w,b,name,created_after=started)
  # R's native trace contains all original plot expressions, not archived composites.
  if (w/'Rplots.pdf').exists():
   out=b/'figures'/name;out.mkdir(parents=True,exist_ok=True);shutil.copy2(w/'Rplots.pdf',out/'R-generated-panels.pdf')
 outputs={}
 for base in STAGES[name]['outputs']:
  for p in (b/base).rglob('*'):
   if p.is_file():outputs[str(p.relative_to(b))]=sha256(p)
 write_json(receipt,dict(inputs=signature,outputs=outputs,elapsed_seconds=time.monotonic()-started,scientific_sources_unchanged=True))

def human(b):
 from .r_runner import workspace,execute
 from .human_v2 import _selection_inputs,primary_behavior_script,primary_model_script
 w=workspace(b,'canonical-human');audit=b/'human-input-audit';audit.mkdir(exist_ok=True)
 for label,src in [('main-preprocessing','analysis/human/preprocessing.Rmd'),('control-preprocessing','analysis/controls/prolific/preprocessing.Rmd'),('main-cleaning','analysis/human/data_cleaning.Rmd'),('control-cleaning','analysis/controls/prolific/data_cleaning.Rmd')]:execute(src,w,b,label)
 _selection_inputs(w,audit)
 run(['Rscript','--vanilla',primary_behavior_script(w,b)],b,'human-behavior',cwd=w)
 shutil.copytree(w/'reproduction_exports',b/'analyses/human-behavior',dirs_exist_ok=True)
 # Authorized cohort substitution only, after the shared selector/exclusions.
 shutil.copy2(w/'data/human/controls/prolific/cleaned/letters_clean.csv',w/'data/human/main/cleaned/letters_clean.csv')
 script=primary_model_script(w,b);script.write_text(script.read_text().replace('run_bootstrap=TRUE','run_bootstrap=FALSE'))
 write_json(b/'scripts/canonical-human-policy.json',dict(window='fixed shared raw first ten selector',control='Prolific-38',point_fit_starts=24,uncertainty='not generated by this workflow'))
 run(['Rscript','--vanilla',script],b,'human-models',cwd=w)
 shutil.copytree(w/'build/analyses/human-models',b/'analyses/human-models',dirs_exist_ok=True)
 out=b/'figures/human';out.mkdir(parents=True,exist_ok=True)
 for p in (b/'analyses/human-models').glob('*.png'):
  if 'bootstrap' not in p.name:shutil.copy2(p,out/p.name)
 # Behavior exporter already writes actual regenerated panels in figures/human-behavior.


def inference(b,input_root=ROOT):
 from .r_runner import prepare_script
 for mode in ['failure-excluded-primary','all-run-robustness']:
  w=b/'work/inference'/mode;d=w/'data/simulations/parameter_sweeps';d.mkdir(parents=True,exist_ok=True)
  for p in (input_root/'data/simulations/parameter_sweeps').glob('*.csv'):shutil.copy2(p,d/p.name)
  for label,source in [('main','analysis/srn/analysis_parameter_sweeps_revised.Rmd'),('S1','analysis/srn/robustness_statistics.R')]:
   p=prepare_script(ROOT/source,w,b/'scripts'/('inference-'+mode+'-'+label+'.R'));text=p.read_text()
   if label=='main':
    if mode.startswith('all-run'):text=text.replace('exclude_learning_failures <- TRUE','exclude_learning_failures <- FALSE').replace('!learning_failure','TRUE')
    text+='\nwrite.csv(as.data.frame(anova(m_weight_linear,m_weight_quad)),file.path(repro_export_dir,"weight_quadratic_LRT.csv"),row.names=TRUE)\nwrite.csv(as.data.frame(anova(m_context_linear,m_context_quad)),file.path(repro_export_dir,"context_quadratic_LRT.csv"),row.names=TRUE)\n'
   else:
    text=text.replace('robustness_fixed_effects <- list()','quadratic_fixed_effects <- list()\nrobustness_fixed_effects <- list()',1)
    if mode.startswith('failure'):text=text.replace('  stopifnot(all(!is.na(runs$condition))','  runs <- runs %>% filter(!learning_failure)\n  stopifnot(all(!is.na(runs$condition))')
    text=text.replace('  fixed <- broom.mixed::tidy(linear','  quadratic_fixed_effects[[sweep_parameter]] <- broom.mixed::tidy(quadratic,effects="fixed") %>% mutate(sweep=sweep_parameter)\n  fixed <- broom.mixed::tidy(linear')
    text+='\nwrite.csv(bind_rows(quadratic_fixed_effects),file.path(repro_export_dir,"S1_quadratic_coefficients.csv"),row.names=FALSE)\n'
   p.write_text(text);run(['Rscript','--vanilla',p],b,'inference-'+mode+'-'+label,cwd=w)
   dest=b/'analyses/srn-inference'/mode;shutil.copytree(w/'reproduction_exports',dest,dirs_exist_ok=True);shutil.rmtree(w/'reproduction_exports')
  if (d/'figures').exists():shutil.copytree(d/'figures',b/'figures/inference'/mode,dirs_exist_ok=True)


def inference_plots(b,input_root=ROOT):
 import pandas as pd
 from srn import param_landscape as p
 source=input_root/'data/simulations/parameter_sweeps';out=b/'figures/inference/original-plot-policy';out.mkdir(parents=True,exist_ok=True)
 for filename,plot in [('weight_scale_sweep.csv',p.plot_weight_scale_sweep),('context_scale_sweep.csv',p.plot_context_scale_sweep),('joint_scale_context_sweep.csv',p.plot_joint_heatmap)]:plot(pd.read_csv(source/filename),out)
 p.plot_learning_rate_size_sweeps(pd.read_csv(source/'learning_rate_sweep.csv'),pd.read_csv(source/'hidden_size_sweep.csv'),out)
 write_json(out/'policy.json',dict(producer='original srn.param_landscape plot functions',plot_policy={'one_dimensional_and_S1':'exclude failed runs from mean/SEM','joint_heatmaps':'all sampled runs; mark cells with all failures','inference':'failure-excluded primary; all-run robustness separately'}))

def verify(b,stages=None):
 from .stages import compare_csv
 rows=[]
 for item in manifest()['implementations']:
  if sha256(ROOT/item['path'])!=item['sha256']:raise ReproductionError('Scientific implementation checksum mismatch: '+item['path'])
 stage_map={'human-behavior':'human','human-models':'human','srn-inference':'inference','srn-statistics':'srn-statistics','srn-state-space':'srn-models'}
 selected=[r for r in manifest()['references'] if not stages or r['stage'] in stages]
 for name in sorted({stage_map[r['stage']] for r in selected}):
  receipt=b/'receipts'/(name+'.json')
  if not receipt.exists():raise ReproductionError('Missing computation receipt: '+name)
  record=read_json(receipt)
  if record['inputs']!=stage_signature(name,Path(record['inputs']['training_input_root'])):raise ReproductionError('Computation inputs changed: '+name)
  if not record['outputs'] or any(not (b/p).exists() or sha256(b/p)!=h for p,h in record['outputs'].items()):raise ReproductionError('Computed output checksum mismatch: '+name)
 for r in manifest()['references']:
  if stages and r['stage'] not in stages:continue
  if sha256(ROOT/r['reference'])!=r['sha256']:raise ReproductionError('Canonical reference checksum mismatch: '+r['reference'])
  p=b/r['generated'];rows.append(dict(path=r['generated'],**(compare_csv(ROOT/r['reference'],p,atol=r['atol'],rtol=r['rtol']) if p.exists() else {'pass':False,'reason':'not recomputed'})))
 write_json(b/'canonical-verification.json',dict(checks=rows,scientific_limitations=manifest()['limitations'],complete_public_release=False))
 print(f"Canonical numeric checks: {sum(r['pass'] for r in rows)}/{len(rows)}")
 if not all(r['pass'] for r in rows):raise ReproductionError('Canonical verification has missing/mismatched results; see canonical-verification.json')


def archived_export(b):
 from pypdf import PdfReader
 records=[]
 for item in read_json(ROOT/'config/figure_assets.json'):
  source=ROOT/item['source_pdf']
  if not source.exists():raise ReproductionError('Archived export requires supplied manuscript PDF: '+item['source_pdf'])
  page=PdfReader(source).pages[item['page']-1]
  matches=[image for image in page.images if image.name==item['image_name']]
  if len(matches)!=1:raise ReproductionError('Archived image missing or ambiguous: '+item['id'])
  dest=b/'figures/archived'/item['output'];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(matches[0].data)
  if sha256(dest)!=item['sha256']:raise ReproductionError('Archived image checksum mismatch: '+item['id'])
  records.append(dict(id=item['id'],mode='historical export only',sha256=sha256(dest)))
 write_json(b/'figures/archived/export-manifest.json',records)
 print('Historical embedded images exported; no computational regeneration claimed.')

def main(argv=None):
 p=argparse.ArgumentParser(__doc__);p.add_argument('command',choices=COMMANDS);p.add_argument('--build',default='build/reviewer');p.add_argument('--dry-run',action='store_true');p.add_argument('--archive');a=p.parse_args(argv)
 b=Path(a.build).resolve()
 if b==ROOT or ROOT.is_relative_to(b) or (b.is_relative_to(ROOT) and b.relative_to(ROOT).parts[0] not in ['build','release']):p.error('Use a dedicated build/ or external output directory')
 b.mkdir(parents=True,exist_ok=True);os.environ.update(MPLBACKEND='Agg',MPLCONFIGDIR=str(b/'.matplotlib'))
 if a.dry_run or a.command=='inspect':print(json.dumps(plan(a.command),indent=2));return 0
 try:
  if a.command=='setup':setup(b)
  elif a.command=='data':data(b,a.archive)
  elif a.command=='verify':verify(b)
  elif a.command=='public-candidate':
   from .reviewer_release import candidate
   candidate(b)
  elif a.command=='export-archived':archived_export(b)
  elif a.command=='figure-1':raise ReproductionError('Original Figure 1 authoring source unavailable. Explicit archived export: make export-archived. No regenerated conceptual figure claimed.')
  elif a.command=='train-srn':
   from .stages import simulations
   data(b);simulations(b)
  else:
   from .versions import source_versions
   source_versions(b);data(b)
   input_root=ROOT
   if a.command=='reproduce-all':
    from .stages import simulations
    simulations(b)
    input_root=b/'simulations'
   for s in COMMANDS[a.command]:stage(b,s,input_root)
   if a.command in ['reproduce','reproduce-all','supplementary']:verify(b)
   if a.command=='tables':verify(b,stages=['human-models','srn-state-space'])
   if a.command=='figure-2':verify(b,stages=['srn-inference'])
   if a.command=='figure-3':verify(b,stages=['srn-statistics'])
   if a.command=='figure-4':verify(b,stages=['human-behavior','human-models','srn-state-space'])
   if a.command=='figure-4':raise ReproductionError('Behavior and point-fit components generated. Human prediction bands are not generated; Figure 4 is incomplete.')
   if a.command in ['tables','supplementary']:
    dest=b/'tables';dest.mkdir(exist_ok=True)
    for r in manifest()['references']:
     if (b/r['generated']).exists():
      d=dest/Path(r['generated']).relative_to('analyses');d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(b/r['generated'],d)
    write_json(dest/'UNRESOLVED.json',dict(human_S3_S4='Human parameter intervals and recovery outputs are not generated.'))
    raise ReproductionError('Available table components generated. Human intervals and recovery are not generated; supplementary output is incomplete.')
 except (ReproductionError,FileNotFoundError,ImportError,ValueError) as e:
  write_json(b/'status'/(a.command+'-blocked.json'),dict(error=str(e)));print('INCOMPLETE: '+str(e),file=sys.stderr);return 2
 (b/'status'/(a.command+'-blocked.json')).unlink(missing_ok=True)
 return 0
if __name__=='__main__':raise SystemExit(main())
