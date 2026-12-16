"""Historial local y cola de tickets persistente, sin depender de Ollama ni Qdrant."""
import os,sqlite3,json,uuid
from pathlib import Path
from datetime import datetime,timezone
from contextlib import contextmanager
ROOT=Path(__file__).resolve().parent
DB=Path(os.environ.get('HELPDESK_DB', ROOT/'runtime/helpdesk.sqlite3'))
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
@contextmanager
def connection():
 DB.parent.mkdir(parents=True,exist_ok=True)
 db=sqlite3.connect(DB,timeout=10)
 db.row_factory=sqlite3.Row
 db.execute('PRAGMA foreign_keys=ON')
 try:
  with db:yield db
 finally:db.close()
def init():
 with connection() as db:
  db.execute('PRAGMA journal_mode=WAL')
  db.executescript("""
  CREATE TABLE IF NOT EXISTS accounts(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE, display_name TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('user','technician')), password_hash TEXT NOT NULL, salt TEXT NOT NULL, created TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY, account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, expires INTEGER NOT NULL);
  CREATE INDEX IF NOT EXISTS sessions_account ON sessions(account_id);
  CREATE TABLE IF NOT EXISTS chats(id TEXT PRIMARY KEY,title TEXT NOT NULL,created TEXT NOT NULL,updated TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'ia');
  CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT,chat_id TEXT NOT NULL REFERENCES chats(id) ON DELETE CASCADE,role TEXT NOT NULL,text TEXT NOT NULL,created TEXT NOT NULL,meta TEXT NOT NULL DEFAULT '{}');
  CREATE INDEX IF NOT EXISTS message_chat ON messages(chat_id,id);
  CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY AUTOINCREMENT,chat_id TEXT NOT NULL UNIQUE REFERENCES chats(id) ON DELETE CASCADE,reason TEXT NOT NULL,priority TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pendiente',created TEXT NOT NULL,updated TEXT NOT NULL,technician TEXT);
  """)
  if 'owner_id' not in {r['name'] for r in db.execute('PRAGMA table_info(chats)')}:
   db.execute('ALTER TABLE chats ADD COLUMN owner_id INTEGER REFERENCES accounts(id)')
  db.execute('CREATE INDEX IF NOT EXISTS chats_owner ON chats(owner_id)')
def new_chat(owner_id=None):
 cid=str(uuid.uuid4());t=now()
 with connection() as db:db.execute('INSERT INTO chats(id,title,created,updated,owner_id) VALUES(?,?,?,?,?)',(cid,'Nueva incidencia',t,t,owner_id))
 return get_chat(cid)
def get_chat(cid):
 with connection() as db:
  row=db.execute('SELECT c.*, a.display_name AS owner_name FROM chats c LEFT JOIN accounts a ON a.id=c.owner_id WHERE c.id=?',(cid,)).fetchone()
  if not row:raise KeyError('Conversación no encontrada.')
  d=dict(row);d['messages']=[dict(m,meta=json.loads(m['meta'])) for m in db.execute('SELECT * FROM messages WHERE chat_id=? ORDER BY id',(cid,))]
  ticket=db.execute('SELECT * FROM tickets WHERE chat_id=?',(cid,)).fetchone();d['ticket']=dict(ticket) if ticket else None
  return d
def list_chats(owner_id=None):
 with connection() as db:
  sql='SELECT c.*, t.id AS ticket_id FROM chats c LEFT JOIN tickets t ON t.chat_id=c.id'
  args=()
  if owner_id is not None:sql+=' WHERE c.owner_id=?';args=(owner_id,)
  return [dict(r) for r in db.execute(sql+' ORDER BY c.updated DESC,c.rowid DESC',args)]
def allowed_chat(cid,account):
 with connection() as db:
  row=db.execute('SELECT c.owner_id, t.id AS ticket_id FROM chats c LEFT JOIN tickets t ON t.chat_id=c.id WHERE c.id=?',(cid,)).fetchone()
  return bool(row and ((account['role']=='user' and row['owner_id']==account['id']) or (account['role']=='technician' and row['ticket_id'] is not None)))
def add_message(cid,role,text,meta=None,db=None):
 if db is None:
  with connection() as conn:return add_message(cid,role,text,meta,conn)
 t=now()
 db.execute('INSERT INTO messages(chat_id,role,text,created,meta) VALUES(?,?,?,?,?)',(cid,role,text,t,json.dumps(meta or {},ensure_ascii=False)))
 db.execute('UPDATE chats SET updated=? WHERE id=?',(t,cid))
 if role=='user':
  db.execute("UPDATE chats SET title=? WHERE id=? AND title='Nueva incidencia'",(' '.join(text.split())[:72] or 'Captura de pantalla',cid))
def list_tickets():
 with connection() as db:return [dict(r) for r in db.execute("SELECT t.*,c.title,a.display_name AS owner_name FROM tickets t JOIN chats c ON c.id=t.chat_id LEFT JOIN accounts a ON a.id=c.owner_id ORDER BY CASE t.status WHEN 'pendiente' THEN 0 WHEN 'en_atencion' THEN 1 ELSE 2 END, CASE t.priority WHEN 'alta' THEN 0 ELSE 1 END,t.updated DESC,t.id DESC")]
def escalate(cid,reason,priority,message,meta=None):
 with connection() as db:
  existing=db.execute('SELECT * FROM tickets WHERE chat_id=?',(cid,)).fetchone()
  if existing:return dict(existing)
  t=now();cur=db.execute('INSERT INTO tickets(chat_id,reason,priority,created,updated) VALUES(?,?,?,?,?)',(cid,reason,priority,t,t))
  db.execute("UPDATE chats SET status='humano',updated=? WHERE id=?",(t,cid))
  add_message(cid,'system',message.format(ticket=f'HD-{cur.lastrowid:05d}'),meta,db)
  return dict(db.execute('SELECT * FROM tickets WHERE id=?',(cur.lastrowid,)).fetchone())
def technician_action(cid,action,text='',name='Técnico'):
 with connection() as db:
  row=db.execute('SELECT * FROM tickets WHERE chat_id=?',(cid,)).fetchone()
  if not row:raise KeyError('Ticket no encontrado.')
  if row['status']=='cerrado':raise ValueError('Este ticket ya está cerrado.')
  if action not in ('accept','reply','close'):raise ValueError('Acción inválida.')
  t=now();status='cerrado' if action=='close' else 'en_atencion'
  db.execute('UPDATE tickets SET status=?,technician=?,updated=? WHERE chat_id=?',(status,name,t,cid))
  if action=='reply':add_message(cid,'human',text,{'technician':name},db)
  elif action=='accept':add_message(cid,'system',f'{name} ha tomado la incidencia.',db=db)
  else:
   if text:add_message(cid,'human',text,{'technician':name},db)
   add_message(cid,'system','El técnico ha cerrado la incidencia.',db=db);db.execute("UPDATE chats SET status='cerrado',updated=? WHERE id=?",(t,cid))
 return get_chat(cid)
def confirm_resolved(cid):
 with connection() as db:
  row=db.execute('SELECT status FROM chats WHERE id=?',(cid,)).fetchone()
  if not row:raise KeyError('Conversación no encontrada.')
  if row['status']!='ia':raise ValueError('El técnico debe cerrar la incidencia escalada.')
  db.execute("UPDATE chats SET status='cerrado',updated=? WHERE id=?",(now(),cid))
  add_message(cid,'system','El usuario ha confirmado que la incidencia está resuelta.',db=db)
 return get_chat(cid)
