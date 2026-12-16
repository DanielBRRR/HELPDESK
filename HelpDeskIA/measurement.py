import json,csv
from pathlib import Path
ROOT=Path(__file__).parent; OUT=ROOT/'results'
def load(name):
 p=OUT/name
 return json.loads(p.read_text(encoding='utf8')) if p.exists() else None
def pct(x):return f'{100*x:.2f} %'
def write_report():
 m=load('ml_metrics.json'); questions=json.loads((ROOT/'data/questions.json').read_text(encoding='utf8')); winner=m['winner']; v=m['test'][winner]
 lines=['# HelpDeskIA — Documento de medición','', '## 1. Datos, procedencia y partición','Los datos son 192 tickets sintéticos redactados específicamente para el proyecto, no extraídos de empresas. Hay seis categorías, ocho familias de síntomas por categoría y cuatro variantes por familia. `data_source.py` genera el CSV con identificador, texto, etiqueta, grupo, partición y origen. Se asignan cinco familias de cada clase a entrenamiento (120), una a validación (24) y dos a test (48); no hay familias compartidas ni textos idénticos. Semilla ML 42. El manual de laboratorio contiene 12 artículos originales; no es una guía corporativa oficial. Las consultas de evaluación son distintas de los tickets exactos del CSV, pero comparten temática. La muestra no permite inferir rendimiento en producción.','', '## 2. ML: resultados ejecutados','Se ajusta TF-IDF dentro de cada pipeline. Se selecciona por F1 macro de validación y se reentrena con train+validación (144). Se informa el test independiente sin cambiar el ganador.','', '| Modelo | F1 validación | Accuracy test | Precision macro | Recall macro | F1 macro |','|---|---:|---:|---:|---:|---:|']
 for n,t in m['test'].items():lines.append(f"| {n} | {pct(m['validation'][n]['f1_macro'])} | "+' | '.join(pct(t[k]) for k in ('accuracy','precision_macro','recall_macro','f1_macro'))+' |')
 lines+=['',f"Ganador por validación: **{winner}**. Accuracy {pct(v['accuracy'])}, {sum(v['confusion'][i][i] for i in range(len(m['labels'])))}/{sum(sum(r) for r in v['confusion'])} aciertos. No se utiliza el test para cambiar el ganador. Con tan pocos casos, la diferencia puede no generalizar.",'','### Matriz de confusión del ganador (filas reales, columnas predichas)','| Real / Pred. | '+' | '.join(m['labels'])+' |','|---|'+'---:|'*len(m['labels'])]
 for label,row in zip(m['labels'],v['confusion']):lines.append('| '+label+' | '+' | '.join(map(str,row))+' |')
 lines+=['','![Matriz de confusión generada a partir del test](../results/confusion.png)','','| Clase | Precision | Recall | F1 | Soporte |','|---|---:|---:|---:|---:|']
 for label in m['labels']:
  r=v['per_class'][label];lines.append(f"| {label} | {pct(r['precision'])} | {pct(r['recall'])} | {pct(r['f1-score'])} | {int(r['support'])} |")
 lines+=['','### Interpretación','Accuracy = aciertos / total; precision = TP/(TP+FP); recall = TP/(TP+FN); F1 = media armónica de precision y recall. Macro promedia por clase con igual peso. El test está equilibrado (8/clase); si una clase dominara el conjunto, predecir siempre esa clase podría producir accuracy alta y recall cero en las otras. Se incluye baseline y métricas por clase. MSE, R² y pesos de regresión lineal no aplican a clasificación multiclase.','', '### Errores observados']
 with (OUT/'predictions.csv').open(encoding='utf8') as f:
  for r in csv.DictReader(f):
   if r['categoria']!=r[winner]:lines.append(f"- {r['id']}: «{r['texto']}» — real {r['categoria']}, predicción {r[winner]}. Hipótesis: vocabulario compartido entre síntomas o escasez de variantes de esa familia; no se ha aislado causalmente.")
 lines+=['','## 3. Pruebas unitarias ejecutadas','14 pruebas unitarias superadas en la revisión 2.0: las siete originales adaptadas y siete adicionales (orientación general, caída de RAG, imagen sola, payload visual, imagen inválida, recuperación 404 y creación del índice). Los mocks no verifican servicios reales. El instalador usa pandas 2.3.3 y reentrena el modelo. Consulta las versiones de la última ejecución en results/ml_metrics.json; los resultados iniciales usaron pandas 2.2.3.','', '![Salida real de unittest](../results/unit_tests.png)','','## 4. Batería RAG y agente','Se calcula hit@3 como consultas con fuente esperada recuperada / consultas con fuente esperada. Acierto de agente exige estado, categoría cuando aplica, recuperación y cita esperadas y términos clave. La coincidencia literal puede penalizar una paráfrasis válida; la revisión humana debe distinguir esto de un error real.','', '| ID | Escenario | Consulta / imagen | Respuesta esperada |','|---|---|---|---|']
 for q in questions:lines.append(f"| {q['id']} | {q['block']} | {q['q']} {q.get('image','')} | {q['expected']} |")
 summary=load('rag_summary.json'); rows=load('rag_agent_results.json')
 lines+=['','### Resultados de extremo a extremo']
 if summary and rows:
  lines+=['| Bloque | Aciertos | Total | Tasa |','|---|---:|---:|---:|']
  for b,r in summary['blocks'].items():lines.append(f"| {b} | {r['aciertos']} | {r['total']} | {pct(r['tasa'])} |")
  lines+=['',f"Hit@3: {pct(summary['hit_at_3'])}. Acierto global: {pct(summary['agent_accuracy'])}.",'']
  for r in rows:
   a=r.get('result',{});lines += [f"#### {r['id']} — {'ACIERTO' if r['passed'] else 'FALLO'}",f"Resultado: {a.get('estado',r.get('error',''))}. {a.get('respuesta','')}",f"Fuentes: {a.get('fuentes',[])}. Fallos detectados: {r['fallos']}. Latencia: {r.get('seconds','no disponible')} s.",f"![Registro visual de ejecución {r['id']}](../results/scenario_{r['id']}.png)",'']
  lines+=['Interpretación de fallos: infraestructura = revisar servicios y modelos; categoría = revisar clasificación y vocabulario; retrieval = revisar filtros, umbral y corpus; cita = revisar prompt y validación; términos = contrastar respuesta semántica con el manual; estado = revisar reglas de enrutamiento. Estas son hipótesis diagnósticas, no causas comprobadas.']
 else:lines+=['**PENDIENTE DE EJECUCIÓN LOCAL.** Ollama y Qdrant no estaban disponibles en el entorno de creación. No hay tasa ni capturas reales de este bloque. Ejecutar `medir.bat`; este apartado se actualiza con resultados, fallos y registros visuales generados a partir de las salidas.']
 lines+=['','## 5. Experimentos de prompting','Se mantienen consulta, categoría y fragmentos constantes para T01–T03; se cruzan control (sin system/few-shot/JSON frente a control completo), seed 42/7 y temperatura 0/0,7. 24 generaciones previstas. Medimos esquema válido, cita esperada y términos requeridos; se conserva respuesta cruda. La comparación no separa el efecto de cada elemento del control.','']
 prompts=load('prompt_summary.json'); raw=load('prompt_results.json')
 if prompts:
  lines+=['| Control | Seed | Temperatura | n | Esquema | Cita | Términos |','|---|---:|---:|---:|---:|---:|---:|']
  for r in prompts:lines.append(f"| {r['controlled']} | {r['seed']} | {r['temperature']} | {r['n']} | {pct(r['schema_rate'])} | {pct(r['citation_rate'])} | {pct(r['terms_rate'])} |")
  for r in raw or []:
   if 'controlled' not in r:lines.append(f"- {r['id']}: no ejecutado: {r.get('error')}");continue
   lines+=['',f"{r['id']}: control={r['controlled']}, seed={r['seed']}, temperature={r['temperature']}",f"![Salida comparativa](../results/prompt_{r['id']}_{int(r['controlled'])}_{r['seed']}_{r['temperature']}.png)"]
 else:lines+=['**PENDIENTE DE EJECUCIÓN LOCAL.** No se han generado respuestas ficticias ni capturas antes/después. `evaluate.py prompts` ejecuta la comparación. Tras medir, revisar cambios de formato, fundamentación y contenido; no asumir que temperature=0 mejora siempre la precisión.']
 lines+=['','## 6. Reproducción y límites','La batería 2.0 añade una incidencia IT inédita y dos rutas visuales con una captura sintética propia. Se mide coincidencia de términos visibles y estado, categoría y fuente; no es una evaluación OCR exhaustiva. La orientación general exige ausencia de fuentes inventadas. La recuperación de Qdrant y visión reales están pendientes de ejecución. La puntuación ML no cubre categorías nuevas.','Desde la raíz, tras instalar, ejecutar `python train.py`, `python -m unittest -v tests`, `python agent.py index`, `python evaluate.py all` dentro del entorno virtual. `results/environment.json` registra versiones, modelos y parámetros en la evaluación en vivo. El script genera registros visuales de salida, no capturas del navegador; añade capturas de la interfaz en al menos tres escenarios para la defensa. No considerar el sistema validado en producción.']
 (ROOT/'docs/03_Medicion.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
if __name__=='__main__':write_report()
