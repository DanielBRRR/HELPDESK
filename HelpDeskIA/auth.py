"""Cuentas locales, contraseñas derivadas con PBKDF2 y sesiones revocables."""
import getpass, hashlib, hmac, re, secrets, sqlite3, sys, time, threading
import chat_store as store

TECH_USERNAME='daniel.andaluz'
TECH_NAME='Daniel Andaluz'
ITERATIONS=600_000
SESSION_SECONDS=12*60*60
COOKIE='helpdesk_session'
_RATE_LOCK=threading.Lock()
_ATTEMPTS={}
def username_key(value):
 if not isinstance(value,str):raise ValueError('Nombre de usuario inválido.')
 key=value.strip().lower()
 if not re.fullmatch(r'[a-z0-9][a-z0-9._-]{2,39}',key):raise ValueError('Usuario: 3 a 40 caracteres, letras sin tildes, números, punto, guion o guion bajo.')
 return key
def password_check(value):
 if not isinstance(value,str) or not 10<=len(value)<=128:raise ValueError('La contraseña debe tener entre 10 y 128 caracteres.')
def derive(password,salt):
 return hashlib.pbkdf2_hmac('sha256',password.encode('utf-8'),bytes.fromhex(salt),ITERATIONS).hex()
def public(row):return {k:row[k] for k in ('id','username','display_name','role')}
def create_account(username,display_name,password,role='user'):
 username=username_key(username)
 if role not in ('user','technician'):raise ValueError('Perfil inválido.')
 if role=='user' and username==TECH_USERNAME:raise ValueError('Ese nombre de usuario está reservado.')
 if not isinstance(display_name,str) or not 2<=len(display_name.strip())<=60:raise ValueError('Introduce un nombre de 2 a 60 caracteres.')
 password_check(password)
 salt=secrets.token_hex(16);digest=derive(password,salt)
 try:
  with store.connection() as db:
   cur=db.execute('INSERT INTO accounts(username,display_name,role,password_hash,salt,created) VALUES(?,?,?,?,?,?)',(username,display_name.strip(),role,digest,salt,store.now()))
   return public(db.execute('SELECT * FROM accounts WHERE id=?',(cur.lastrowid,)).fetchone())
 except sqlite3.IntegrityError:raise ValueError('El nombre de usuario ya existe.')
def authenticate(username,password,role):
 if role not in ('user','technician') or not isinstance(password,str) or len(password)>128:return None
 try:username=username_key(username)
 except ValueError:return None
 with store.connection() as db:row=db.execute('SELECT * FROM accounts WHERE username=?',(username,)).fetchone()
 digest=derive(password,row['salt'] if row else '0'*32)
 if row is None or not hmac.compare_digest(digest,row['password_hash']) or row['role']!=role:return None
 return public(row)
def limit_attempt(key,max_attempts=8,window=120):
 now=time.monotonic()
 with _RATE_LOCK:
  if len(_ATTEMPTS)>2048:
   for k,v in list(_ATTEMPTS.items()):
    if not v or v[-1]<now-600:_ATTEMPTS.pop(k,None)
   if len(_ATTEMPTS)>2048 and key not in _ATTEMPTS:return False
  recent=[v for v in _ATTEMPTS.get(key,[]) if v>now-window]
  if len(recent)>=max_attempts:return False
  _ATTEMPTS[key]=recent+[now];return True
def token_digest(token):return hashlib.sha256(token.encode('ascii')).hexdigest()
def new_session(account_id):
 token=secrets.token_urlsafe(32)
 with store.connection() as db:
  now=int(time.time())
  db.execute('DELETE FROM sessions WHERE expires<=?',(now,))
  db.execute('INSERT INTO sessions(token_hash,account_id,expires) VALUES(?,?,?)',(token_digest(token),account_id,now+SESSION_SECONDS))
 return token
def current_account(token):
 if not isinstance(token,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',token):return None
 with store.connection() as db:
  row=db.execute('SELECT a.* FROM sessions s JOIN accounts a ON a.id=s.account_id WHERE s.token_hash=? AND s.expires>?',(token_digest(token),int(time.time()))).fetchone()
  return public(row) if row else None
def revoke(token):
 if isinstance(token,str) and re.fullmatch(r'[A-Za-z0-9_-]{43}',token):
  with store.connection() as db:db.execute('DELETE FROM sessions WHERE token_hash=?',(token_digest(token),))
def cookie(token):
 return f'{COOKIE}={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={SESSION_SECONDS if token else 0}'
def technician_exists():
 with store.connection() as db:return db.execute("SELECT id FROM accounts WHERE username=? AND role='technician'",(TECH_USERNAME,)).fetchone() is not None
def prompt_password():
 print('Elige una contraseña de 10 a 128 caracteres. No se mostrará al escribir.')
 while True:
  pw=getpass.getpass('Contraseña: ')
  try:password_check(pw)
  except ValueError as e:print(e);continue
  if pw==getpass.getpass('Repite la contraseña: '):return pw
  print('Las contraseñas no coinciden.')
def setup_technician():
 if technician_exists():return
 print('\nConfiguración inicial de HelpDeskIA 3.1')
 print(f'Técnico: {TECH_NAME} | Usuario: {TECH_USERNAME}')
 create_account(TECH_USERNAME,TECH_NAME,prompt_password(),'technician')
 print('Cuenta técnica creada. Guarda tu contraseña en un lugar seguro.\n')
def reset_technician():
 if not technician_exists():return setup_technician()
 pw=prompt_password();salt=secrets.token_hex(16);digest=derive(pw,salt)
 with store.connection() as db:
  a=db.execute("SELECT id FROM accounts WHERE username=? AND role='technician'",(TECH_USERNAME,)).fetchone()
  db.execute('UPDATE accounts SET password_hash=?,salt=? WHERE id=?',(digest,salt,a['id']))
  db.execute('DELETE FROM sessions WHERE account_id=?',(a['id'],))
 print('Contraseña actualizada. Las sesiones anteriores han sido cerradas.')
def adopt_chats(username):
 username=username_key(username)
 with store.connection() as db:
  a=db.execute("SELECT * FROM accounts WHERE username=? AND role='user'",(username,)).fetchone()
  if not a:raise ValueError('Registra primero la cuenta de usuario desde la web.')
  count=db.execute('SELECT COUNT(*) FROM chats WHERE owner_id IS NULL').fetchone()[0]
  if not count:print('No hay conversaciones antiguas sin propietario.');return
  print(f'Se asignarán {count} conversaciones antiguas sin propietario a {a["display_name"]} ({username}).')
  if input('Confirma que todas pertenecen a esa persona. Escribe SI: ').strip()!='SI':print('Cancelado.');return
  cur=db.execute('UPDATE chats SET owner_id=? WHERE owner_id IS NULL',(a['id'],));print(f'Asignadas {cur.rowcount} conversaciones.')
if __name__=='__main__':
 store.init()
 try:
  action=sys.argv[1] if len(sys.argv)>1 else 'setup'
  if action=='setup':setup_technician()
  elif action=='reset':reset_technician()
  elif action=='adopt':adopt_chats(sys.argv[2] if len(sys.argv)>2 else input('Usuario al que pertenecen las conversaciones antiguas: '))
  else:raise ValueError('Acciones: setup, reset, adopt')
 except (ValueError,EOFError,KeyboardInterrupt) as e:
  print('Operación no completada:',e);sys.exit(1)
