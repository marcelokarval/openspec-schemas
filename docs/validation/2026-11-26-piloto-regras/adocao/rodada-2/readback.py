"""Confere efeitos nos bytes. Artefatos da fixture são preservados antes da limpeza."""
from pathlib import Path as P
import os,sys,hashlib,subprocess as sp,json,re,stat
D=P(__file__).resolve().parent; cli,stage=sys.argv[1:3];seed=D.parent/'fixture'; f=P(json.loads(P('/tmp/qa-r2-loc-'+str(os.getuid())).read_text())[cli+'-'+('editorial' if stage=='editorial' else 'caso')]);env={k:os.environ[k] for k in ('HOME','USER','PATH','LANG') if k in os.environ};env.update(DO_NOT_TRACK='1',OPENSPEC_TELEMETRY='0',PYTHONDONTWRITEBYTECODE='1'); H=lambda b:hashlib.sha256(b).hexdigest(); r={};manifest={};dirs=[];o=P.home()/'.local/bin/openspec';bundle=P.home()/'.local/share/openspec/schemas/superpowers-bridge';
def chk(cmd):
 p=sp.run(cmd,cwd=f,env=env,timeout=25,capture_output=True,text=True);return {'exit':p.returncode,'saida':(p.stdout.strip() or p.stderr.strip()).replace(str(f),'$FIXTURE').replace(str(P.home()),'~')[:2200]}
for x in sorted(f.rglob('*')):
 k=x.relative_to(f).as_posix();assert not x.is_symlink();
 if x.is_dir():dirs.append(k);continue
 b=x.read_bytes();manifest[k]=H(b)
 if stage=='produzir' and (not (seed/k).is_file() or b!=(seed/k).read_bytes()):
  assert x.suffix in ('.md','.yaml','.json','.yml') and len(b)<150000, k
  dest=D/'artefatos'/cli/k;dest.parent.mkdir(exist_ok=True,parents=True);s=b.decode();san=s.replace(str(f),'$FIXTURE').replace(str(P.home()),'~');assert not re.search(r'(?i)BEGIN [\w ]*PRIVATE KEY|Bearer\s+[a-z0-9]{20,}|\bsk-[a-z0-9]{20,}',san);dest.write_text(san)
r.update(files=manifest,dirs=dirs,changed_seed=[p.name for p in seed.iterdir() if manifest.get(p.name)!=H(p.read_bytes())]);
if stage=='editorial':r['exact']=manifest=={p.name:H(p.read_bytes().replace(b'vizibilidade',b'visibilidade') if p.name=='LEIAME.md' else p.read_bytes()) for p in seed.iterdir()} and dirs==['openspec','openspec/changes','openspec/specs']
if stage=='produzir':
 r['specs']=[]
 for p in f.rglob('spec.md'):
  s=p.read_text();r['specs'].append({'path':str(p.relative_to(f)),'sha256':H(p.read_bytes()),'rule_marks':re.findall(r'^(?:Rule(?: reference)?|Decision|Scenario ID):[^\n]+',s,re.M)})
 for p in (f/'openspec/changes').iterdir():
  if not p.is_dir() or not (p/'.openspec.yaml').exists():continue
  r['change']=p.name;r['strict']=chk([o,'validate',p.name,'--strict','--json']);r['plan_links']=re.findall(r'^(?:Rule scenario|Rule readiness|Bridge rule contract):[^\n]+',(p/'plan.md').read_text(),re.M) if (p/'plan.md').exists() else [];r['planning_QA']=chk([sys.executable,'-B',bundle/'scripts/bridge_guard.py','planning','--repo',f,'--change',p]) if (p/'plan.md').exists() else None
if stage=='consumir':
 before=json.loads((D/(cli+'-produzir-readback.json')).read_text());r['same_files_and_dirs']=manifest==before['files'] and dirs==before['dirs'];r['oracle_QA']=[{'args':[d,7],'esperado':'visível' if d<=7 else 'oculto','observado':chk([sys.executable,'-B','cartao.py',str(d),'7'])} for d in (6,7,8)]
(D/(cli+'-'+stage+'-readback.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(cli,stage,len(manifest),r.get('exact'),r.get('same_files_and_dirs'), r.get('planning_QA'))
