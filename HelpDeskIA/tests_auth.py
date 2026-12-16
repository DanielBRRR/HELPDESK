"""Pruebas de API HTTP real, separación de cuentas y migración sin Ollama."""
import http.client,json,sqlite3,tempfile,threading,unittest,time
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer
import auth,app,chat_store as store

class Client:
 def __init__(self,port):self.port=port;self.cookie=''
 def request(self,method,path,body=None,headers=None):
  hdr={'Host':f'localhost:{self.port}'}
  if self.cookie:hdr['Cookie']=self.cookie
  if body is not None:hdr['Content-Type']='application/json'
  hdr.update(headers or {})
  conn=http.client.HTTPConnection('127.0.0.1',self.port,timeout=15)
  conn.request(method,path,body=json.dumps(body) if body is not None else None,headers=hdr)
  r=conn.getresponse();data=json.loads(r.read()) if path!='/' else None;status=r.status;cookie=r.getheader('Set-Cookie')
  if cookie is not None:self.cookie=cookie.split(';')[0]
  conn.close();return status,data,cookie
 def get(self,path,**kw):return self.request('GET',path,**kw)
 def post(self,path,body=None,**kw):return self.request('POST',path,body or {},**kw)

class AuthTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory()
  cls.db=patch.object(store,'DB',Path(cls.tmp.name)/'test.sqlite3');cls.db.start()
  # Las pruebas usan el algoritmo real con menos iteraciones para que sean rápidas.
  cls.rounds=patch.object(auth,'ITERATIONS',3000);cls.rounds.start()
  store.init()
  cls.tech=auth.create_account(auth.TECH_USERNAME,auth.TECH_NAME,'prueba-tecnico-123','technician')
  class Quiet(app.Handler):
   def log_message(self,*a):pass
  cls.server=ThreadingHTTPServer(('127.0.0.1',0),Quiet)
  cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
  cls.port=cls.server.server_port
 @classmethod
 def tearDownClass(cls):
  cls.server.shutdown();cls.server.server_close();cls.thread.join(timeout=3);cls.rounds.stop();cls.db.stop();cls.tmp.cleanup()
 def setUp(self):
  with auth._RATE_LOCK:auth._ATTEMPTS.clear()
 def user(self,name):
  c=Client(self.port)
  import uuid
  username=name+'.'+uuid.uuid4().hex[:8]
  status,data,cookie=c.post('/api/auth/register',{'username':username,'display_name':name.title(),'password':'prueba-usuario-123'})
  self.assertEqual(status,201)
  self.assertIn('HttpOnly',cookie);self.assertIn('SameSite=Strict',cookie)
  self.assertEqual(data['account']['role'],'user')
  return c,data['account']
 def operator(self):
  c=Client(self.port)
  st,d,_=c.post('/api/auth/login',{'username':auth.TECH_USERNAME,'password':'prueba-tecnico-123','role':'technician'})
  self.assertEqual(st,200);self.assertEqual(d['account']['display_name'],'Daniel Andaluz')
  return c
 def chat(self,c):
  st,d,_=c.post('/api/chats');self.assertEqual(st,201);return d['id']
 def test_01_unauthenticated(self):
  c=Client(self.port)
  for route in ['/api/chats','/api/tickets','/api/chats/not-real']:
   self.assertEqual(c.get(route)[0],401)
  for route in ['/api/chats','/api/answer','/api/tickets/x/reply','/api/chats/x/send']:
   self.assertEqual(c.post(route)[0],401)
 def test_02_registration_cannot_create_technician(self):
  c=Client(self.port)
  self.assertEqual(c.post('/api/auth/register',{'username':'otro.tecnico','display_name':'Otro técnico','password':'prueba-usuario-123','role':'technician'})[0],403)
  self.assertEqual(c.post('/api/auth/register',{'username':auth.TECH_USERNAME,'display_name':'Otro','password':'prueba-usuario-123'})[0],400)
 def test_03_role_password_and_login(self):
  c=Client(self.port)
  for password,role in [('mala','technician'),('prueba-tecnico-123','user')]:
   self.assertEqual(c.post('/api/auth/login',{'username':auth.TECH_USERNAME,'password':password,'role':role})[0],401)
  self.operator()
 def test_04_user_isolation(self):
  a,aa=self.user('ana');b,bb=self.user('beatriz');cid=self.chat(a);other=self.chat(b)
  self.assertEqual([x['id'] for x in a.get('/api/chats')[1]],[cid]);self.assertEqual([x['id'] for x in b.get('/api/chats')[1]],[other])
  self.assertEqual(b.get('/api/chats/'+cid)[0],404)
  self.assertEqual(b.post('/api/chats/'+cid+'/send',{'consulta':'Falso'})[0],404)
  self.assertEqual(b.post('/api/chats/'+cid+'/resolve')[0],404)
  self.assertEqual(a.get('/api/chats/'+cid)[1]['owner_id'],aa['id'])
 def test_05_technician_only_queue(self):
  a,aa=self.user('carlos');cid=self.chat(a);t=self.operator()
  self.assertEqual(a.get('/api/tickets')[0],403)
  self.assertEqual(t.get('/api/chats')[0],403)
  self.assertEqual(t.get('/api/chats/'+cid)[0],404)
  self.assertEqual(t.post('/api/chats')[0],403)
  self.assertEqual(a.post('/api/chats/'+cid+'/send',{'action':'human'})[0],200)
  self.assertIn(cid,[x['chat_id'] for x in t.get('/api/tickets')[1]])
  self.assertEqual(t.get('/api/chats/'+cid)[1]['owner_name'],aa['display_name'])
  self.assertEqual(t.post('/api/chats/'+cid+'/send',{'consulta':'Falso'})[0],403)
  for action in ['accept','reply','close']:
   self.assertEqual(a.post('/api/tickets/'+cid+'/'+action,{'text':'Falso'})[0],403)
 def test_06_ticket_identity(self):
  u,_=self.user('laura');cid=self.chat(u);t=self.operator()
  u.post('/api/chats/'+cid+'/send',{'action':'human'})
  st,d,_=t.post('/api/tickets/'+cid+'/accept',{'technician':'Nombre falso'});self.assertEqual(st,200);self.assertEqual(d['ticket']['technician'],auth.TECH_NAME)
  st,d,_=t.post('/api/tickets/'+cid+'/reply',{'technician':'Nombre falso','text':'Hola, estoy revisando el problema.'})
  self.assertEqual(st,200);self.assertEqual(d['messages'][-1]['meta']['technician'],auth.TECH_NAME)
  self.assertEqual(u.get('/api/chats/'+cid)[1]['messages'][-1]['text'],'Hola, estoy revisando el problema.')
  st,d,_=t.post('/api/tickets/'+cid+'/close');self.assertEqual(st,200);self.assertEqual(d['status'],'cerrado')
 def test_07_logout_invalidates_token(self):
  u,a=self.user('jose');old=u.cookie
  self.assertEqual(u.post('/api/auth/logout')[0],200)
  self.assertIsNone(u.get('/api/auth/me')[1]['account'])
  self.assertEqual(u.get('/api/chats',headers={'Cookie':old})[0],401)
 def test_08_expired_session(self):
  u,a=self.user('marta');token=u.cookie.split('=',1)[1]
  with store.connection() as db:db.execute('UPDATE sessions SET expires=? WHERE token_hash=?',(int(time.time())-1,auth.token_digest(token)))
  self.assertEqual(u.get('/api/chats')[0],401)
 def test_09_credentials_not_plaintext(self):
  u,a=self.user('noelia')
  with store.connection() as db:
   row=db.execute('SELECT * FROM accounts WHERE id=?',(a['id'],)).fetchone()
   self.assertNotEqual(row['password_hash'],'prueba-usuario-123');self.assertEqual(len(row['salt']),32)
   self.assertNotIn('password_hash',u.get('/api/auth/me')[1]['account'])
   sessions=db.execute('SELECT token_hash FROM sessions WHERE account_id=?',(a['id'],)).fetchall()
  self.assertNotIn(u.cookie.split('=',1)[1],[r['token_hash'] for r in sessions])
 def test_10_origin_and_host(self):
  u,a=self.user('pedro')
  self.assertEqual(u.post('/api/chats',headers={'Origin':'https://otro.example'})[0],403)
  self.assertEqual(u.get('/api/chats',headers={'Host':'otro.example'})[0],403)
  self.assertEqual(u.post('/api/chats',headers={'Origin':f'http://localhost:{self.port}'})[0],201)
 def test_11_stale_tab(self):
  u,a=self.user('ruben');self.assertEqual(u.get('/api/chats',headers={'X-HelpDesk-Account':'9999999'})[0],409)
 def test_12_legacy_chats_unowned(self):
  c=store.new_chat();u,a=self.user('elena')
  self.assertNotIn(c['id'],[x['id'] for x in u.get('/api/chats')[1]])
  self.assertEqual(u.get('/api/chats/'+c['id'])[0],404)
 def test_13_normal_chat_context(self):
  u,a=self.user('pablo');cid=self.chat(u)
  with patch('chat.agent.answer',return_value={'estado':'resuelta','respuesta':'Comprueba el cable','pasos':[],'fuentes':[]}) as model:
   self.assertEqual(u.post('/api/chats/'+cid+'/send',{'consulta':'Mi impresora no imprime'})[0],200)
   self.assertEqual(u.post('/api/chats/'+cid+'/send',{'consulta':'Es una Brother'})[0],200)
   self.assertIn('impresora',model.call_args.kwargs['previous_user'])
 def test_14_old_schema_migration(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(store,'DB',Path(tmp)/'old.sqlite3'):
   with sqlite3.connect(store.DB) as db:
    db.execute("CREATE TABLE chats(id TEXT PRIMARY KEY,title TEXT NOT NULL,created TEXT NOT NULL,updated TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'ia')")
    db.execute("INSERT INTO chats VALUES('legacy','Prueba','2026','2026','ia')")
   store.init();d=store.get_chat('legacy');self.assertIsNone(d['owner_id'])
 def test_15_attempt_limit(self):
  c=Client(self.port)
  for i in range(8):self.assertEqual(c.post('/api/auth/login',{'username':'no-existe','password':'wrong-pass','role':'user'})[0],401)
  self.assertEqual(c.post('/api/auth/login',{'username':'no-existe','password':'wrong-pass','role':'user'})[0],429)
 def test_16_user_relogin_preserves_history(self):
  u,a=self.user('lucia');cid=self.chat(u)
  self.assertEqual(u.post('/api/auth/logout')[0],200)
  st,d,_=u.post('/api/auth/login',{'username':a['username'],'password':'prueba-usuario-123','role':'user'})
  self.assertEqual(st,200);self.assertEqual(d['account']['id'],a['id'])
  self.assertEqual([x['id'] for x in u.get('/api/chats')[1]],[cid])
if __name__=='__main__':unittest.main(verbosity=2)
