"""Code-only public candidate; no unreviewed datasets or participant metadata."""
from pathlib import Path
import shutil,json,re
from .common import ROOT,ReproductionError,sha256,write_json

def candidate(build):
 dest=build/'public-candidate'
 if dest.exists():raise ReproductionError('Candidate exists; use a fresh BUILD')
 roots=['repro','srn','scripts','analysis','config','references','environments','docs','experiments/human','tests']
 for base in roots:
  for p in (ROOT/base).rglob('*'):
   if not p.is_file() or '__pycache__' in p.parts or '.git' in p.parts:continue
   allowed=['.py','.r','.rmd','.json','.md','.csv','.txt','.html','.js','.css']
   if base=='experiments/human':allowed+=['.svg','.wav','.mp3','.ogg','.png']
   if p.suffix.lower() not in allowed:continue
   if p.name.startswith('.') or p.suffix.lower()=='.html' and base=='analysis':continue
   # Generated files in build/ are not exported.
   out=dest/p.relative_to(ROOT);out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,out)
 for name in ['README.md','Makefile','LICENSE','CITATION.cff','.python-version','.gitignore']:
  shutil.copy2(ROOT/name,dest/name)
 (dest/'data/simulations').mkdir(parents=True,exist_ok=True)
 (dest/'data/README.md').write_text('Public inputs are described by config/data_archives.json. No private participant data are included. Run make data to verify installed inputs or provide an authorized archive. No public download URL is configured.\n')
 shutil.copy2(ROOT/'data/simulations/README.md',dest/'data/simulations/README.md')
 # No scientific source edits. Fail visibly if a file contains a known recruitment ID.
 candidates=[]
 pattern=re.compile(r'(?<![a-f0-9])[a-f0-9]{24}(?![a-f0-9])',re.I)
 for p in dest.rglob('*'):
  if p.is_file() and pattern.search(p.read_text(errors='replace')):candidates.append(str(p.relative_to(dest)))
 write_json(dest/'PUBLIC_CANDIDATE.json',dict(status='code-only export; external inputs required',data_included=False,identifier_scan_candidates=candidates,configuration='config/release_manifest.json',public_data_manifest='config/data_archives.json',published=False,files={str(p.relative_to(dest)):sha256(p) for p in sorted(dest.rglob('*')) if p.is_file() and p.name!='PUBLIC_CANDIDATE.json'}))
 if candidates:raise ReproductionError('Candidate requires source-content privacy review: '+', '.join(candidates))
 print('Code-only public candidate:',dest)
