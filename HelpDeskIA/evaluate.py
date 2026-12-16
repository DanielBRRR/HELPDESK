import json,time,traceback,base64
from collections import defaultdict
from pathlib import Path
import agent
import platform
ROOT=Path(__file__).parent; OUT=ROOT/'results'; QUESTIONS=json.loads((ROOT/'data/questions.json').read_text(encoding='utf8'))
def dump(name,obj):(OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
def capture(name,lines):
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 import textwrap
 wrapped=[]
 for l in lines:wrapped.extend(textwrap.wrap(str(l),width=108,replace_whitespace=False) or [''])
 fig=plt.figure(figsize=(12,max(2.4,.24*len(wrapped)+.8)),facecolor='#f4f6f9');fig.text(.025,.96,'\n'.join(wrapped),va='top',fontfamily='DejaVu Sans Mono',fontsize=9,color='#15283c');fig.savefig(OUT/name,dpi=130,bbox_inches='tight',pad_inches=.3);plt.close(fig)
def live():
 results=[];groups=defaultdict(list)
 for q in QUESTIONS:
  start=time.monotonic()
  try:
   image=base64.b64encode((ROOT/'data'/q['image']).read_bytes()).decode() if q.get('image') else None
   a=agent.answer(q['q'],image=image);state=a['estado']==q['state'];cat=q.get('category') is None or a['categoria']==q['category'];rag=q.get('source') is None or q['source'] in [r['id'] for r in a['recuperados']];cited=q.get('source') is None or q['source'] in a['fuentes'];body=agent.norm(a['respuesta']+' '+' '.join(a['pasos']));terms=all(agent.norm(t) in body for t in q.get('terms',[]));vision=all(agent.norm(t) in agent.norm(a.get('imagen_lectura') or '') for t in q.get('vision_terms',[]));no_sources=not q.get('no_sources') or not a['fuentes'];ok=state and cat and rag and cited and terms and vision and no_sources
   checks=dict(estado=state,categoria=cat,retrieval=rag,cita=cited,terminos=terms,vision=vision,sin_fuentes=no_sources);failure=[k for k,v in checks.items() if not v]
   row=dict(id=q['id'],block=q['block'],expected=q,result=a,checks=checks,passed=ok,fallos=failure,seconds=round(time.monotonic()-start,3))
  except Exception as e:row=dict(id=q['id'],block=q['block'],expected=q,passed=False,error=str(e),fallos=['infraestructura_o_ejecucion'])
  results.append(row);groups[q['block']].append(row);print(q['id'],row['passed'],row.get('fallos'));dump('rag_agent_results.json',results)
  capture('scenario_'+q['id']+'.png',[q['id']+' / '+q['block'],q['q'],'Esperado: '+q['expected'],'Resultado de ejecución: '+str(row.get('result',{}).get('estado',row.get('error'))),'Lectura visual: '+str(row.get('result',{}).get('imagen_lectura','')),'Respuesta: '+str(row.get('result',{}).get('respuesta','')),'Fuentes: '+str(row.get('result',{}).get('fuentes',[])),'Checks: '+str(row.get('checks',{})),'Fallos: '+str(row['fallos'])])
 source_cases=[r for r in results if r['expected'].get('source')];summary={b:{'aciertos':sum(r['passed'] for r in rs),'total':len(rs),'tasa':sum(r['passed'] for r in rs)/len(rs)} for b,rs in groups.items()};dump('rag_summary.json',dict(blocks=summary,hit_at_3=sum(r.get('checks',{}).get('retrieval',False) for r in source_cases)/len(source_cases),agent_accuracy=sum(r['passed'] for r in results)/len(results),failures=[{'id':r['id'],'fallos':r['fallos'],'error':r.get('error')} for r in results if not r['passed']]))
def prompts():
 rows=[]
 for q in QUESTIONS[:3]:
  try:
   cat,_=agent.classify(q['q']);ctx=agent.retrieve(q['q'],cat)
   if not agent.supported(q['q'],ctx):ctx=agent.retrieve(q['q'])
   ctx=[r for r in ctx if r['score']>=agent.THRESHOLD]
   if not ctx:raise RuntimeError('No hay contexto suficiente para comparar')
  except Exception as e:rows.append({'id':q['id'],'error':str(e)});continue
  for controlled in (False,True):
   for seed in (42,7):
    for temp in (0,0.7):
     row=dict(id=q['id'],controlled=controlled,seed=seed,temperature=temp,context=[r['id'] for r in ctx]);start=time.monotonic()
     try:
      raw=agent.generate(q['q'],cat,ctx,seed,temp,controlled);row['raw']=raw
      try:obj=agent.validate(raw,ctx);row['schema_ok']=True;row['expected_citation']=q['source'] in obj['fuentes']
      except Exception:row['schema_ok']=False;row['expected_citation']=False
      row['terms_ok']=all(agent.norm(t) in agent.norm(raw) for t in q['terms']);row['seconds']=round(time.monotonic()-start,3)
     except Exception as e:row['error']=str(e)
     rows.append(row);dump('prompt_results.json',rows)
     capture(f"prompt_{q['id']}_{int(controlled)}_{seed}_{temp}.png",[q['q'],f'Control={controlled} seed={seed} temperature={temp}',str(row.get('raw',row.get('error'))),f"Esquema: {row.get('schema_ok')} | Cita: {row.get('expected_citation')} | Términos: {row.get('terms_ok')}"])
 dump('prompt_results.json',rows)
 grouped=defaultdict(list)
 for r in rows:
  if 'controlled' in r:grouped[(r['controlled'],r['seed'],r['temperature'])].append(r)
 dump('prompt_summary.json',[dict(controlled=k[0],seed=k[1],temperature=k[2],n=len(v),schema_rate=sum(x.get('schema_ok',False) for x in v)/len(v),citation_rate=sum(x.get('expected_citation',False) for x in v)/len(v),terms_rate=sum(x.get('terms_ok',False) for x in v)/len(v)) for k,v in grouped.items()])
if __name__=='__main__':
 import sys
 mode=sys.argv[1] if len(sys.argv)>1 else 'all'
 metadata={'python':platform.python_version(),'platform':platform.platform(),'ollama_model':agent.LLM,'embedding_model':agent.EMBED,'vision_model':agent.VISION,'threshold':agent.THRESHOLD,'top_k':agent.TOP_K,'chunk_words':agent.CHUNK_WORDS,'overlap':agent.OVERLAP}
 for key,url in [('ollama_version',agent.OLLAMA+'/api/version'),('ollama_models',agent.OLLAMA+'/api/tags'),('qdrant_version',agent.QDRANT+'/')]:
  try:metadata[key]=agent.req('GET',url,timeout=5)
  except Exception as e:metadata[key]={'error':str(e)}
 dump('environment.json',metadata)
 if mode in ('all','rag'):live()
 if mode in ('all','prompts'):prompts()

 if mode=='all':
  from measurement import write_report
  write_report()
