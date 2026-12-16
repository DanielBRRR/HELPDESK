"""Reglas transparentes + red neuronal de intención; no confundir con diagnóstico."""
import re,unicodedata
from functools import lru_cache
from pathlib import Path
import joblib
ROOT=Path(__file__).resolve().parent
THRESHOLD=.78
REASONS={'humano':'Solicitud de atención humana','enfado':'Posible enfado o frustración del usuario','sin_resolver':'La incidencia sigue sin resolverse','ia_no_resuelve':'La IA no ha podido ofrecer una solución fiable','manual':'Escalado solicitado desde la interfaz'}
def norm(text):
 return ''.join(c for c in unicodedata.normalize('NFD',text.lower()) if unicodedata.category(c)!='Mn')
@lru_cache(maxsize=1)
def model():
 return joblib.load(ROOT/'results/escalation_model.joblib')
def detect(text,has_advice=False):
 t=norm(text)
 if not t.strip():return {'intencion':'normal','puntuacion':None,'metodo':'sin_texto','escalar':False}
 neg_human=bool(re.search(r'\bno (?:quiero|necesito|prefiero|hace falta|me hace falta|deseo|pido)\b.{0,45}\b(humano|persona|tecnico|operador|agente|soporte humano)\b',t))
 neg_anger=bool(re.search(r'\bno (?:estoy|me siento)\b.{0,18}\b(cabreado|enfadado|molesto|frustrado|harto|furioso)',t))
 human=bool(re.search(r'\b(?:hablar|contactar|comunicarme)\s+con\s+(?:un[ao]?\s+|el\s+|la\s+)?(?:humano|persona|tecnico|operador|agente|alguien|soporte humano|servicio tecnico)\b|\b(?:pasame|pasadme|derivame|transfiereme|comunicame|ponme en contacto)\b|\b(?:escala|escalar|deriva)\b.{0,40}\b(incidencia|caso|tecnico|humano|soporte)\b|\b(?:quiero|prefiero|necesito|solicito)\b.{0,30}\b(?:atencion humana|persona real|agente humano|tecnico real|un humano|un tecnico|un operador)\b',t))
 anger=bool(re.search(r'\b(?:estoy|me siento|me teneis)\s+(?:muy\s+|totalmente\s+|cada vez mas\s+)?(?:cabread\w*|enfadad\w*|frustrad\w*|hart\w*|furios\w*|indignad\w*|desesperad\w*)\b|\b(?:hasta (?:los cojones|las narices|el gorro)|puta mierda|esto es una mierda|esto es una verguenza|me estais tomando el pelo|me esta sacando de quicio)\b',t))
 failure=bool(re.search(r'\b(?:sigue sin funcionar|sigue igual|sigue fallando|no se ha solucionado|no se ha resuelto|no se resolvio|no se soluciono|no ha funcionado|no has resuelto|no me has podido ayudar|no ha servido|el error persiste|el fallo persiste|no me sirve esa respuesta|no funciona nada|no funciona|no se arregla)\b|\b(?:he probado|ya lo intente|he seguido|he hecho)\b.{0,75}\b(?:nada|no va|no funciona|sigue|persiste|no cambia)\b',t))
 for label,hit in [('humano',human and not neg_human),('enfado',anger and not neg_anger),('sin_resolver',failure and has_advice)]:
  if hit:return {'intencion':label,'puntuacion':None,'metodo':'regla','escalar':True}
 try:
  m=model();p=m.predict_proba([text])[0];i=p.argmax();label=str(m.classes_[i]);score=float(p[i])
  allowed=not ((label=='humano' and neg_human) or (label=='enfado' and neg_anger) or (label=='sin_resolver' and not has_advice))
  return {'intencion':label,'puntuacion':score,'metodo':'MLP','escalar':bool(label!='normal' and allowed and score>=THRESHOLD)}
 except Exception:
  return {'intencion':'normal','puntuacion':None,'metodo':'reglas (MLP no disponible)','escalar':False}
