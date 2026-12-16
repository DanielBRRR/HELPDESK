from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json,math
from pathlib import Path
from urllib.parse import urlsplit
from http.cookies import SimpleCookie,CookieError
from agent import answer
import chat,chat_store as store,auth
ROOT=Path(__file__).resolve().parent

class APIError(Exception):
 def __init__(self,status,reason):self.status=status;self.reason=reason

class Handler(BaseHTTPRequestHandler):
 def common_headers(self,ctype):
  self.send_header('Content-Type',ctype)
  self.send_header('Cache-Control','no-store')
  self.send_header('X-Content-Type-Options','nosniff')
  self.send_header('X-Frame-Options','DENY')
  self.send_header('Referrer-Policy','no-referrer')
  self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'")
 def json_response(self,data,status=200,cookie=None):
  self.send_response(status);self.common_headers('application/json; charset=utf-8')
  if cookie is not None:self.send_header('Set-Cookie',cookie)
  self.end_headers();self.wfile.write(json.dumps(data,ensure_ascii=False).encode())
 def check_local(self,post=False):
  # El servidor es exclusivamente local. Rechaza hosts ajenos (DNS rebinding).
  host=self.headers.get('Host','').lower()
  port=self.server.server_port
  if host not in ('localhost','127.0.0.1',f'localhost:{port}',f'127.0.0.1:{port}'):
   raise APIError(403,'Host no permitido.')
  if post:
   origin=self.headers.get('Origin')
   if (origin and origin.lower()!=f'http://{host}') or self.headers.get('Sec-Fetch-Site')=='cross-site':
    raise APIError(403,'Origen no permitido.')
 def session_token(self):
  try:
   jar=SimpleCookie();jar.load(self.headers.get('Cookie',''))
   return jar[auth.COOKIE].value if auth.COOKIE in jar else None
  except CookieError:return None
 def require_account(self,role=None):
  a=auth.current_account(self.session_token())
  if not a:raise APIError(401,'Inicia sesión para continuar.')
  expected=self.headers.get('X-HelpDesk-Account')
  if expected is not None and expected!=str(a['id']):raise APIError(409,'La cuenta activa ha cambiado. Vuelve a iniciar sesión.')
  if role and a['role']!=role:raise APIError(403,'No tienes permiso para esta acción.')
  return a
 def require_chat(self,cid,account):
  # Se devuelve 404 también si existe pero pertenece a otro usuario.
  if not store.allowed_chat(cid,account):raise APIError(404,'Conversación o ticket no encontrado.')
 def do_GET(self):
  path=urlsplit(self.path).path
  try:
   self.check_local()
   if path=='/':
    self.send_response(200);self.common_headers('text/html; charset=utf-8');self.end_headers();self.wfile.write((ROOT/'index.html').read_bytes());return
   if path=='/api/auth/me':data={'account':auth.current_account(self.session_token())}
   elif path=='/api/chats':
    a=self.require_account('user');data=store.list_chats(a['id'])
   elif path=='/api/tickets':
    self.require_account('technician');data=store.list_tickets()
   elif path.startswith('/api/chats/') and len(path.split('/'))==4:
    a=self.require_account();cid=path.split('/')[3];self.require_chat(cid,a);data=store.get_chat(cid)
   else:self.json_response({'error':'Ruta no encontrada.'},404);return
   self.json_response(data)
  except APIError as e:self.json_response({'error':e.reason},e.status)
  except KeyError:self.json_response({'error':'Conversación no encontrada.'},404)
  except Exception:self.json_response({'error':'No se pudo leer el almacenamiento local.'},503)
 def do_POST(self):
  path=urlsplit(self.path).path
  try:
   self.check_local(post=True)
   if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':raise ValueError('Se requiere JSON.')
   size=int(self.headers.get('Content-Length',0))
   if not 0<size<=(4096 if path.startswith('/api/auth/') else 14_100_000):raise ValueError('Petición demasiado grande.')
   data=json.loads(self.rfile.read(size))
   if not isinstance(data,dict):raise ValueError('Se requiere un objeto JSON.')
   if path=='/api/auth/register':
    if data.get('role','user')!='user':raise APIError(403,'El alta pública solo permite cuentas de usuario.')
    if not auth.limit_attempt('register:'+self.client_address[0],max_attempts=10,window=120):raise APIError(429,'Demasiados intentos. Espera dos minutos.')
    a=auth.create_account(data.get('username'),data.get('display_name'),data.get('password'),'user')
    auth.revoke(self.session_token())
    self.json_response({'account':a},201,auth.cookie(auth.new_session(a['id'])));return
   if path=='/api/auth/login':
    username=data.get('username','')
    try:key=auth.username_key(username)
    except ValueError:key='invalid'
    ip=self.client_address[0]
    if not auth.limit_attempt('login-global:'+ip,max_attempts=30,window=120) or not auth.limit_attempt('login:'+ip+':'+key):
     raise APIError(429,'Demasiados intentos. Espera dos minutos.')
    a=auth.authenticate(username,data.get('password'),data.get('role'))
    if not a:raise APIError(401,'Usuario, contraseña o perfil incorrecto.')
    auth.revoke(self.session_token())
    self.json_response({'account':a},cookie=auth.cookie(auth.new_session(a['id'])));return
   if path=='/api/auth/logout':
    auth.revoke(self.session_token());self.json_response({'ok':True},cookie=auth.cookie(''));return
   if path=='/api/chats':
    a=self.require_account('user');self.json_response(store.new_chat(a['id']),201);return
   parts=path.split('/')
   if path=='/api/answer' or (len(parts)==5 and parts[1:3]==['api','chats'] and parts[4]=='send'):
    a=self.require_account('user')
    if path!='/api/answer':self.require_chat(parts[3],a)
    q=data.get('consulta','');image=data.get('imagen');seed=int(data.get('seed',42));temp=float(data.get('temperature',0));action=data.get('action')
    if not isinstance(q,str) or len(q)>4000 or (image is not None and (not isinstance(image,str) or len(image)>14_000_000)) or not (q.strip() or image or action) or not math.isfinite(temp) or not 0<=temp<=2 or not 0<=seed<=2147483647:raise ValueError('Introduce texto o una imagen y parámetros válidos.')
    if path=='/api/answer':
     result=answer(q.strip(),seed,temp,image);self.json_response(result,503 if result.get('estado')=='error' else 200)
    else:self.json_response(chat.send(parts[3],q.strip(),image,seed,temp,action))
    return
   if len(parts)==5 and parts[1:3]==['api','chats'] and parts[4]=='resolve':
    a=self.require_account('user');self.require_chat(parts[3],a)
    with chat.lock(parts[3]):result=store.confirm_resolved(parts[3])
    self.json_response(result);return
   if len(parts)==5 and parts[1:3]==['api','tickets'] and parts[4] in ('accept','reply','close'):
    a=self.require_account('technician');cid=parts[3];self.require_chat(cid,a);message=data.get('text','')
    if not isinstance(message,str) or len(message)>4000 or (parts[4]=='reply' and not message.strip()):raise ValueError('Mensaje inválido.')
    # La identidad se toma de la sesión, nunca del cuerpo que envía el navegador.
    with chat.lock(cid):result=store.technician_action(cid,parts[4],message.strip(),a['display_name'])
    self.json_response(result);return
   self.json_response({'error':'Ruta no encontrada.'},404)
  except APIError as e:self.json_response({'error':e.reason},e.status)
  except KeyError:self.json_response({'error':'Conversación o ticket no encontrado.'},404)
  except (ValueError,TypeError,OverflowError) as e:self.json_response({'estado':'error','error':str(e),'respuesta':str(e)},400)
  except Exception as e:
   print('Error interno:',type(e).__name__,flush=True)
   self.json_response({'estado':'error','error':'Error de almacenamiento o servidor.','respuesta':'Error de almacenamiento o servidor.'},503)
if __name__=='__main__':
 store.init()
 try:auth.setup_technician()
 except (EOFError,KeyboardInterrupt,ValueError) as e:
  print('No se pudo configurar la cuenta técnica:',e,flush=True);raise SystemExit(1)
 print('HelpDeskIA 3.1: http://127.0.0.1:8080',flush=True)
 ThreadingHTTPServer(('127.0.0.1',8080),Handler).serve_forever()
