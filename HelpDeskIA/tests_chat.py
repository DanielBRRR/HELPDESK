"""Pruebas del MLP, persistencia, escalado y transferencia; Ollama se simula."""
import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import chat_store as store,chat,escalation

def answer(estado='resuelta',**kwargs):
 return dict(estado=estado,respuesta='Comprueba la conexión.',pasos=['Revisa conexión'],fuentes=['IMP01-0'],trace=['test'],**kwargs)
class ChatTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.patch=patch.object(store,'DB',Path(self.temp.name)/'test.sqlite3');self.patch.start();store.init();self.cid=store.new_chat()['id']
 def tearDown(self):
  self.patch.stop();self.temp.cleanup()
 def send(self,text,**kw):return chat.send(self.cid,text,**kw)
 def test_history_and_context(self):
  with patch('chat.agent.answer',return_value=answer()) as a:
   self.send('Mi impresora no imprime');d=self.send('Es una Brother')
   self.assertEqual(len(d['messages']),4);self.assertIn('Mi impresora',a.call_args.kwargs['previous_user']);self.assertIn('Comprueba',a.call_args.kwargs['history'])
  store.init();self.assertEqual(store.get_chat(self.cid)['messages'][-1]['text'],'Comprueba la conexión.')
 def test_request_human_without_ollama(self):
  with patch('chat.agent.answer') as a:
   d=self.send('Quiero hablar con un humano');self.assertEqual(d['status'],'humano');a.assert_not_called()
   self.send('Necesito darte más información');a.assert_not_called()
  self.assertEqual(len(store.list_tickets()),1);self.assertEqual(store.get_chat(self.cid)['messages'][-1]['role'],'user')
 def test_angry(self):
  with patch('chat.agent.answer') as a:
   d=self.send('Estoy harto de esto');a.assert_not_called();self.assertEqual(d['ticket']['priority'],'alta')
 def test_negative_human(self):
  self.assertFalse(escalation.detect('No quiero hablar con un humano')['escalar'])
  self.assertFalse(escalation.detect('No estoy cabreado')['escalar'])
 def test_initial_problem_not_escalated(self):
  with patch('chat.agent.answer',return_value=answer()):
   self.assertEqual(self.send('Mi impresora no funciona')['status'],'ia')
 def test_mlp_model_active(self):
  self.assertTrue(escalation.model().named_steps['mlp'])
  d=escalation.detect('El portátil tiene la pantalla negra')
  self.assertEqual(d['metodo'],'MLP');self.assertFalse(d['escalar'])
 def test_failed_attempt(self):
  with patch('chat.agent.answer',return_value=answer()):
   self.send('Mi impresora no imprime')
   self.assertEqual(self.send('Sigue sin funcionar')['status'],'humano')
 def test_button(self):
  d=self.send('',action='human');self.assertEqual(d['status'],'humano')
 def test_llm_cannot_solve(self):
  with patch('chat.agent.answer',return_value=answer('escalar')):
   self.assertEqual(self.send('La VPN no conecta')['status'],'humano')
 def test_llm_flag(self):
  with patch('chat.agent.answer',return_value=answer(requiere_humano=True)):
   self.assertEqual(self.send('La VPN no conecta')['status'],'humano')
 def test_repeated_uncertainty(self):
  with patch('chat.agent.answer',return_value=answer('aclarar')):
   self.assertEqual(self.send('No funciona')['status'],'ia')
   self.assertEqual(self.send('El programa da un error')['status'],'humano')
 def test_backend_exception(self):
  with patch('chat.agent.answer',side_effect=RuntimeError()):
   self.assertEqual(self.send('Mi impresora no imprime')['status'],'humano')
 def test_queue_reply_close(self):
  self.send('',action='human');d=store.technician_action(self.cid,'accept',name='Ana');self.assertEqual(d['ticket']['status'],'en_atencion')
  d=store.technician_action(self.cid,'reply','Revisaré tu equipo.',name='Ana');self.assertEqual(d['messages'][-1]['role'],'human')
  self.assertEqual(store.get_chat(self.cid)['messages'][-1]['text'],'Revisaré tu equipo.')
  d=store.technician_action(self.cid,'close',name='Ana');self.assertEqual(d['status'],'cerrado')
  with self.assertRaises(ValueError):self.send('Otro problema')
 def test_user_confirm_resolution(self):
  with patch('chat.agent.answer',return_value=answer()):self.send('Mi impresora no imprime')
  self.assertEqual(store.confirm_resolved(self.cid)['status'],'cerrado');self.assertEqual(store.list_tickets(),[])
 def test_image_reading_not_raw(self):
  with patch('chat.agent.answer',return_value=answer(imagen_lectura='Error de impresora')):
   d=self.send('',image='pretend-base64')
  self.assertTrue(d['messages'][0]['meta']['imagen_adjunta']);self.assertNotIn('pretend-base64',str(d));self.assertIn('Error de impresora',str(d))
 def test_chat_isolation(self):
  other=store.new_chat()['id'];self.send('',action='human');self.assertEqual(store.get_chat(other)['messages'],[])
if __name__=='__main__':unittest.main(verbosity=2)
