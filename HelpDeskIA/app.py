from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json,math
from pathlib import Path
from agent import answer
ROOT=Path(__file__).resolve().parent
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path!='/':self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write((ROOT/'index.html').read_bytes())
 def do_POST(self):
  if self.path!='/api/answer':self.send_error(404);return
  try:
   size=int(self.headers.get('Content-Length',0))
   if not 0<size<=14_100_000:raise ValueError('Petición demasiado grande.')
   data=json.loads(self.rfile.read(size));q=data.get('consulta','');image=data.get('imagen');seed=int(data.get('seed',42));temp=float(data.get('temperature',0))
   if not isinstance(q,str) or len(q)>4000 or not (q.strip() or image) or not math.isfinite(temp) or not 0<=temp<=2 or not 0<=seed<=2147483647:raise ValueError('Introduce texto o una imagen y parámetros válidos.')
   result=answer(q.strip(),seed,temp,image);status=503 if result.get('estado')=='error' else 200
  except (ValueError,TypeError) as e:result={'estado':'error','respuesta':str(e)};status=400
  except Exception as e:result={'estado':'error','respuesta':str(e),'avisos':['Comprueba Ollama, los modelos y Docker. Consulta la guía de instalación.']};status=503
  self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(json.dumps(result,ensure_ascii=False).encode())
if __name__=='__main__':
 print('HelpDeskIA: http://127.0.0.1:8080',flush=True);ThreadingHTTPServer(('127.0.0.1',8080),Handler).serve_forever()
