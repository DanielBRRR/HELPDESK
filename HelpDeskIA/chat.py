"""Orquestación del chat y del escalado (human-in-the-loop)."""
import threading
import agent,chat_store as store,escalation
_LOCKS={};_GUARD=threading.Lock()
def lock(cid):
 with _GUARD:return _LOCKS.setdefault(cid,threading.RLock())
def request_escalation(cid,reason,analysis=None):
 label=escalation.REASONS[reason];priority='alta' if reason=='enfado' else 'normal'
 intro='Siento que la experiencia esté siendo frustrante. ' if reason=='enfado' else ''
 return store.escalate(cid,label,priority,intro+'He registrado la incidencia {ticket} para revisión por un técnico. Queda en la cola local; todavía no está asignada a una persona.',{'escalado':reason,'intencion':analysis})
def context(messages):
 # No se guardan las imágenes originales. Se utiliza su descripción generada.
 last=messages[-10:]
 docs=[];users=[]
 for m in last:
  if m['role']=='user':
   if not m['meta'].get('action'):users.append(m['text'][:600])
   docs.append('Usuario: '+m['text'][:650])
  elif m['role']=='assistant':
   visual=m['meta'].get('imagen_lectura')
   if visual:users.append('Observación visual no verificada: '+visual[:650])
   docs.append('IA: '+m['text'][:650]+' '+(' '.join(m['meta'].get('pasos',[])))[:500])
   if visual:docs.append('Imagen: '+visual[:650])
 return '\n'.join(docs)[-3600:], '\n'.join(users)[-2000:]
def send(cid,text,image=None,seed=42,temperature=0,action=None):
 with lock(cid):
  current=store.get_chat(cid)
  if current['status']=='cerrado':raise ValueError('Esta incidencia está cerrada. Crea una nueva conversación.')
  if action not in (None,'human','unresolved'):raise ValueError('Acción inválida.')
  previous=current['messages']
  if action:
   text='Quiero hablar con un técnico.' if action=='human' else 'No se ha resuelto la incidencia.'
  user_text=text or 'Captura adjunta'
  store.add_message(cid,'user',user_text,{'imagen_adjunta':bool(image),'action':action} if action else {'imagen_adjunta':bool(image)})
  if current['status']=='humano':
   return store.get_chat(cid)  # La IA deja de responder; el técnico recibe el mensaje.
  if action:
   request_escalation(cid,'humano' if action=='human' else 'sin_resolver')
   return store.get_chat(cid)
  advice=[m for m in previous if m['role']=='assistant' and m['meta'].get('estado') in ('resuelta','orientacion_general','lectura_visual')]
  analysis=escalation.detect(text,has_advice=bool(advice))
  if analysis['escalar']:
   request_escalation(cid,analysis['intencion'],analysis)
   return store.get_chat(cid)
  history,prior=context(previous)
  try:
   result=agent.answer(text,seed,temperature,image,history=history,previous_user=prior)
  except Exception:
   result={'estado':'error','respuesta':'No he podido completar el diagnóstico automático.','avisos':['Comprueba la conexión de los servicios locales.'],'pasos':[],'fuentes':[],'trace':['error_agente']}
  result['intencion']=analysis
  result['trace']=list(result.get('trace',[]))+['evaluar_escalado']
  result.pop('raw',None)  # No guardar contenido bruto innecesario.
  store.add_message(cid,'assistant',result.get('respuesta','No se ha obtenido respuesta.'),result)
  status=result.get('estado')
  # Dos respuestas consecutivas sin documentación/claras: evitar un bucle de IA.
  weak={'orientacion_general','aclarar'}
  prev_ai=next((m for m in reversed(previous) if m['role']=='assistant'),None)
  repeated= status in weak and prev_ai is not None and prev_ai['meta'].get('estado') in weak
  if result.get('requiere_humano') or status in ('escalar','error','lectura_visual') or repeated:
   request_escalation(cid,'ia_no_resuelve',analysis)
  return store.get_chat(cid)
