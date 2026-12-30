"""Executor local, sem histórico da raiz. Eventos em memória, somente excertos no disco."""
import json,os,sys,hashlib,time,signal,re,subprocess as sp,select
from pathlib import Path as P
D=P(__file__).resolve().parent
cli,stage=sys.argv[1:3]; assert cli in ('codex','opencode','agy') and stage in ('produzir','consumir','editorial'); paths=json.loads(P('/tmp/qa-r2-loc-'+str(os.getuid())).read_text());f=P(paths[cli+'-'+('editorial' if stage=='editorial' else 'caso')]); assert f.parent==P('/tmp') and f.is_dir() and not f.is_symlink();env={k:os.environ[k] for k in ('HOME','USER','LOGNAME','PATH','LANG','LC_ALL','TERM','XDG_RUNTIME_DIR','DBUS_SESSION_BUS_ADDRESS','SHELL','XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_STATE_HOME','XDG_CACHE_HOME') if k in os.environ};env.update(PWD=str(f)); os.chdir(f);p=sp.check_output([sys.executable,'-B',D.parent/'prompt.py',stage],text=True).rstrip('\n');H=lambda b:hashlib.sha256(b).hexdigest();assert H(p.encode())==json.loads((D/'entrada.json').read_text())['prompts'][stage];limit={'produzir':900,'consumir':360,'editorial':300}[stage];fn=D/(cli+'-'+stage+'.json');now=time.monotonic();r={'cli':cli,'stage':stage,'timeout_s':limit,'sha_prompt':H(p.encode()),'events':{},'operations':[],'messages':[]};
def save():
 r['elapsed']=round(time.monotonic()-now);t=fn.with_suffix('.tmp');t.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');t.replace(fn)
def clean(s):
 s=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',str(s));s=s.replace(str(f),'$FIXTURE').replace(str(P.home()),'~');s=re.sub(r'https?://\S+|\b[\w.+-]+@[\w.-]+\.[A-Za-z]+|(?i:bearer\s+\S+|(?:api_key|password|token)\s*[:=]\s*\S+)','[redigido]',s);s=re.sub(r'\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b','[id]',s);return s
if cli=='agy':
 os.execvpe('timeout',['timeout','-k','4',str(limit),'agy','--add-dir',str(f),'--sandbox'],env)
cmd=['codex','-a','never','exec','-C',str(f),'-s','read-only' if stage=='consumir' else 'workspace-write','--ephemeral','--skip-git-repo-check','--json','-'] if cli=='codex' else ['opencode','run','--format','json',p];q=sp.Popen(cmd,env=env,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.STDOUT,start_new_session=True);q.stdin.write((p+'\n').encode() if cli=='codex' else b'');q.stdin.close();r['delivery']='stdin exclusivo escrito' if cli=='codex' else 'argv único';save(); buf=b''
def line(b):
 s=b.decode(errors='replace');
 try:j=json.loads(s);t=j['type']
 except (ValueError,KeyError,TypeError):
  if re.search(r'error|failed|denied|timed out',s,re.I): r['messages'].append(clean(s)[:480]);save()
  return
 r['events'][t]=r['events'].get(t,0)+1;i=j.get('item') or j.get('part') or {};op=i.get('type');st=i.get('state') or {}; cmd=i.get('command') or st.get('input') or {};v=i.get('text') if t=='text' or op=='agent_message' else None
 if t in ('error','turn.failed'):v=j.get('message') or j.get('error');
 if v:r['messages'].append(clean(v)[:2600]);
 if (op=='command_execution' and t=='item.completed') or t=='tool_use':r['operations'].append({'tool':i.get('tool') or op,'input':clean(cmd)[:480],'exit':i.get('exit_code',st.get('status'))});
 save()
while True:
 if time.monotonic()-now>limit:
  r['timed_out']=True;os.killpg(q.pid,signal.SIGTERM);break
 if select.select([q.stdout],[],[],1)[0]:
  b=os.read(q.stdout.fileno(),65536)
  if not b:break
  buf+=b
  while b'\n' in buf:b,buf=buf.split(b'\n',1);line(b)
if buf:line(buf)
try:r['exit']=q.wait(4)
except sp.TimeoutExpired:os.killpg(q.pid,signal.SIGKILL);r['exit']=q.wait()
save();print(cli,stage,r['exit'],r['elapsed'])
