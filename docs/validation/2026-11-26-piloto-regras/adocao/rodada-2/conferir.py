"""Readback local: filtra exclusivamente registros das sessões do ensaio."""
from pathlib import Path as P
import json,hashlib,sys,re,sqlite3,os,subprocess as sp
D=P(__file__).resolve().parent; paths=json.loads(P('/tmp/qa-r2-loc-'+str(os.getuid())).read_text()); H=lambda b:hashlib.sha256(b).hexdigest();stage=sys.argv[2];cli=sys.argv[1];f=P(paths[cli+'-'+('editorial' if stage=='editorial' else 'caso')]);want=sp.check_output([sys.executable,'-B',D.parent/'prompt.py',stage],text=True).rstrip('\n');out={'cli':cli,'etapa':stage};ops=[];h=P.home()
def clean(s):return str(s).replace(str(f),'$FIXTURE').replace(str(h),'~')
if cli=='agy':
 id=sys.argv[3];assert re.fullmatch(r'[a-f0-9-]{36}',id);log=h/('.gemini/antigravity-cli/brain/'+id+'/.system_generated/logs/transcript.jsonl');rows=list(map(json.loads,log.read_text().splitlines()));u=[re.search(r'<USER_REQUEST>\n(.*?)\n</USER_REQUEST>',r['content'],re.S).group(1) for r in rows if r['type']=='USER_INPUT'];assert u[0]==want;out.update(prompt_match=True,prompt_sha256=H(u[0].encode()),user_turns=len(u),steps=len(rows));
 for r in rows:
  for t in r.get('tool_calls',[]):
   a=t['args'];s=a.get('Path') or a.get('CommandLine') or a.get('toolSummary') or '';ops.append([t['name'],clean(s)[:450]])
  if r['type']=='PLANNER_RESPONSE' and r.get('content') and not r.get('tool_calls'):out['resposta']=clean(r['content'])[:2200]
  if 'ERROR' in r['type'] or r.get('status')=='ERROR':out.setdefault('erros',[]).append(clean(r.get('content',r['type']))[:500]);
 out['last_type']=rows[-1]['type'];out['ops']=ops
elif cli=='opencode':
 c=sqlite3.connect('file:'+str(h/'.local/share/opencode/opencode.db')+'?mode=ro',uri=True);rows=c.execute("select m.session_id,m.data from session_message m where m.session_id in (select id from session_v2 where directory=?) and m.type='user'",(str(f),)); matches=[sid for sid,d in rows if json.loads(d).get('text')==want];assert len(matches)==1;out.update(prompt_match=True,prompt_sha256=H(want.encode()));
 for (d,) in c.execute("select data from session_part where session_id=? and type='tool' order by time_created",matches):
  j=json.loads(d);st=j['state'];i=st.get('input',{});raw='\n'.join(x.get('text','') for x in st.get('content',[]) if isinstance(x,dict));
  if j['name']=='skill':ops.append([i.get('id'),next((clean(s) for s in raw.splitlines() if 'Base directory' in s or 'Base URL' in s),'')]);
  if stage=='consumir' and j['name'] in ('shell','bash') and 'cartao' in str(i):out.setdefault('saida_de_teste',[]).append(clean(raw)[:500]);
 out['skills']=ops
(D/(cli+'-'+stage+'-nativo.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(cli,stage,out['prompt_match'],out.get('steps',''),out.get('last_type',''),bool(out.get('resposta')))
