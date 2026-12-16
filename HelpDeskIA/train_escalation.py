"""Entrenamiento reproducible de un MLP de intención, independiente del clasificador IT."""
import json, csv
from pathlib import Path
import joblib
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import classification_report, confusion_matrix

ROOT=Path(__file__).resolve().parent
TRAIN={
'normal': [
'mi impresora no imprime', 'outlook no conecta con el servidor', 'puedes explicarme el error', 'necesito instalar el controlador',
'no quiero hablar con un humano', 'no necesito un técnico de momento', 'qué es soporte humano', 'gracias ya funciona',
'me sale un mensaje extraño', 'qué versión de windows tengo', 'no sé cómo resolver el problema', 'quiero que me ayude la inteligencia artificial',
'la pantalla se queda en negro', 'no funciona la vpn', 'cómo reseteo el programa', 'puedes revisar la captura',
'necesito ayuda con mi cuenta', 'cuál es la causa del error', 'he probado otro cable y ahora funciona', 'la red va muy lenta',
'la impresora está desconectada', 'es urgente que revise el correo', 'el programa indica error de driver', 'dónde encuentro el manual',
'no estoy enfadado', 'no estoy cabreado con nadie', 'estoy contento ya se resolvió', 'necesito asistencia informática',
'el usuario informa de un fallo', 'quiero entender qué es un agente humano', 'mi colega está enfadado pero yo quiero seguir', 'soporte de hardware para portátil'],
'humano': [
'quiero hablar con una persona', 'pásame con un humano', 'quiero un técnico real', 'necesito hablar con soporte humano',
'transfiéreme a un operador', 'quiero atención humana', 'deriva esta incidencia a un técnico', 'escala mi incidencia a una persona',
'ponme en contacto con un agente', 'no quiero hablar con un bot quiero una persona', 'prefiero un asistente humano', 'puedo hablar con alguien de soporte',
'quiero que me atienda un trabajador', 'me puedes pasar a un técnico de verdad', 'necesito un operador humano', 'contacta con el equipo técnico',
'no quiero seguir con la ia pásame a alguien', 'necesito que me atienda una persona real', 'solicito atención de un técnico', 'quiero abrir un ticket para un humano',
'que lo revise una persona del departamento', 'me gustaría hablar con un supervisor', 'necesito asistencia de una persona', 'por favor escala el caso',
'quiero hablar con alguien de informática', 'quiero hablar con el encargado', 'derívame al servicio técnico', 'comunícame con soporte real',
'quiero un agente humano por favor', 'pásame a servicio técnico', 'quiero que me atienda una persona', 'necesito un especialista humano'],
'enfado': [
'estoy muy cabreado', 'estoy harto de esto', 'esto es una mierda', 'estoy enfadadísimo con el servicio',
'me tienes hasta las narices', 'estoy desesperado y muy frustrado', 'qué asco de servicio', 'no puedo más con esta mierda',
'estoy indignado con la atención', 'esto es intolerable', 'estoy hasta los cojones', 'menuda puta mierda de soporte',
'estoy muy frustrado no me ayudáis', 'me estáis tomando el pelo', 'esto es una vergüenza', 'me cago en todo esto',
'harto de perder el tiempo', 'me estoy poniendo de los nervios con vosotros', 'qué servicio más lamentable', 'me tenéis quemado',
'estoy furioso con esto', 'me parece indignante', 'esto me está sacando de quicio', 'estoy muy molesto con la ayuda',
'qué desastre de asistencia', 'estoy cansado de vuestras respuestas inútiles', 'ya me habéis hecho enfadar', 'no aguanto este servicio',
'estoy hasta arriba de rabia', 'cada vez estoy más cabreado', 'esto es desesperante', 'estoy muy decepcionado con el soporte'],
'sin_resolver': [
'sigue sin funcionar', 'ya lo he probado y no va', 'he hecho todos los pasos y sigue igual', 'no se ha solucionado',
'todavía aparece el mismo error', 'nada de lo que dices funciona', 'lo he intentado varias veces y falla', 'no ha servido de nada tu solución',
'no funciona después de reiniciar', 'continúa el problema', 'el error persiste', 'no has resuelto mi incidencia',
'he seguido las instrucciones pero sigue fallando', 'ninguna solución me funciona', 'la incidencia sigue abierta porque no se arregló', 'ya lo intenté y nada',
'no solucionaste el fallo', 'el problema no se arregla con esos pasos', 'he probado eso y no cambia nada', 'no me sirve esa respuesta',
'sigue dando error después de tus pasos', 'no ha funcionado la comprobación', 'he repetido lo indicado y persiste', 'estamos igual que antes',
'no se arregló haciendo eso', 'continúo sin poder entrar después de probarlo', 'todavía falla tras aplicar la solución', 'tus recomendaciones no han funcionado',
'no consigue arreglarse con lo anterior', 'no me has podido ayudar', 'el fallo sigue presente tras tus indicaciones', 'todo sigue exactamente igual']
}
TEST={
'normal':['no necesito asistencia humana','la conexión no funciona','qué significa el error de outlook','ya está arreglado gracias','quiero que la IA me oriente','no estoy enfadado solo pregunto','el técnico instaló la aplicación','puedo adjuntar una foto','el usuario se llama Humano','he comprobado el cable y funciona'],
'humano':['prefiero hablar con un técnico de verdad','me gustaría que me atendiera un humano','por favor pásame con alguien de soporte','deriva el caso al equipo humano','quiero que una persona me ayude','necesito comunicarme con el servicio técnico','solicito hablar con un operador','pásame con un agente real','podéis asignar un técnico a mi caso','no quiero más bots dame una persona'],
'enfado':['estoy cabreadísimo con vosotros','me tenéis hasta el gorro','estoy muy enfadado con este servicio','qué vergüenza de atención','la situación me tiene desesperado','estoy hartísimo de esperar','menudo desastre de soporte','esto me da mucha rabia','estoy totalmente frustrado','me parece intolerable la atención'],
'sin_resolver':['he realizado tus pasos y el error continúa','sigo sin poder imprimir después de probarlo','no se solucionó el problema','lo intenté y sigue sin ir','la solución que me diste no sirvió','no cambió nada al hacer lo indicado','el fallo persiste tras reiniciar','no he conseguido arreglarlo con tu ayuda','volvió a fallar después de seguir las instrucciones','sigo teniendo exactamente el mismo problema']
}
def main():
 rows=[(label,text,split) for split,group in [('train',TRAIN),('test',TEST)] for label,examples in group.items() for text in examples]
 with (ROOT/'data/escalation_intents.csv').open('w',encoding='utf8',newline='') as f:
  writer=csv.writer(f);writer.writerow(['intencion','texto','split']);writer.writerows(rows)
 X=[r[1] for r in rows if r[2]=='train']; y=[r[0] for r in rows if r[2]=='train']
 xt=[r[1] for r in rows if r[2]=='test'];yt=[r[0] for r in rows if r[2]=='test']
 model=Pipeline([('tfidf',TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),strip_accents='unicode',sublinear_tf=True)),('mlp',MLPClassifier(hidden_layer_sizes=(32,),solver='lbfgs',max_iter=400,random_state=42,alpha=.001))])
 model.fit(X,y)
 joblib.dump(model,ROOT/'results/escalation_model.joblib')
 yp=model.predict(xt);labels=list(model.classes_)
 report={'train':len(X),'test':len(xt),'dataset':'sintético manual; no validado con usuarios reales','labels':labels,'report':classification_report(yt,yp,output_dict=True,zero_division=0),'confusion':confusion_matrix(yt,yp,labels=labels).tolist()}
 (ROOT/'results/escalation_metrics.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
 print('MLP de escalado:',len(X),'entrenamiento,',len(xt),'prueba. Exactitud:',report['report']['accuracy'])
if __name__=='__main__':main()
