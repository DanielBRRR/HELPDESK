# HelpDeskIA 2.0 — Documento de decisiones

## 1. Problema y límites
Se selecciona soporte IT de primer nivel porque tiene categorías identificables, procedimientos escritos y casos ambiguos. El sistema orienta, no administra equipos ni resuelve incidencias automáticamente. Se evitan datos hospitalarios y credenciales. La base documental es de laboratorio, no documentación oficial de una empresa.

## 2. Arquitectura y herramientas
| Decisión | Alternativa | Justificación / coste |
|---|---|---|
| Orquestador Python con rutas explícitas | Tool calling autónomo | Orden y trazabilidad reproducibles; menor autonomía para casos complejos. ML condiciona la búsqueda, no es un apéndice. |
| Ollama local y Qwen2.5:3b | API remota / modelo mayor | Sin envío a proveedor durante inferencia local; tamaño moderado para portátil. Menor capacidad en consultas complejas; comprobar en batería. |
| Qdrant persistente | Búsqueda en memoria | Permite similitud coseno, filtros de categoría y persistencia tras reiniciar. Añade Docker. |
| nomic-embed-text local | TF-IDF como recuperación o embeddings remotos | Busca similitud semántica y usa prefijos de consulta/documento. Se comparte el mismo modelo al indexar y consultar. Su calidad en español se verificará; no se presupone superioridad. |
| REST con requests | Framework agente de alto nivel | Menos dependencias y visibilidad del contenido enviado. Exige controlar errores y validación. |

## 3. Chunking y recuperación
- Se conserva el límite de cada artículo: ventana de 100 palabras, solapamiento de 20 (20 %) cuando un artículo supera la ventana. No son tokens. El paso es 80 palabras. Cada fragmento contiene id, categoría, título, keywords y texto; el vector incluye los tres últimos campos relevantes (título, keywords y texto).
- Los 12 artículos actuales tienen 33–49 palabras: generan 12 chunks, sin solapamiento efectivo. La política permite ampliar el corpus sin perder contexto entre ventanas; no se afirma haber medido su superioridad. Para validar el efecto, añade artículos largos y compara 50/10, 100/20 y 200/40 con batería actualizada.
- Top-k=3 limita información irrelevante y coste de generación. Distancia coseno compara orientación de vectores. Umbral 0,40 es una hipótesis inicial, no una calibración empírica. Se exige además coincidencia de palabras clave: reduce respuestas fuera de ámbito pero puede rechazar sinónimos. La búsqueda global se activa si la filtrada no ofrece evidencia; una categoría errónea con evidencia superficial puede impedir ese fallback.
- La colección se reconstruye cuando cambia la dimensión/modelo o corpus. No mezclar vectores de modelos distintos.

## 4. Prompting
| Parámetro | Valor inicial | Motivo |
|---|---|---|
| System prompt | Rol, límites, evidencia, formato español | Reduce instrucciones fuera de dominio; no garantiza inmunidad. |
| Few-shot | Un ejemplo consulta/respuesta con cita | Enseña formato y correspondencia documental; puede sesgar la respuesta. |
| JSON + validación | respuesta, pasos, fuentes | Hace la salida consumible y comprueba IDs. No demuestra veracidad semántica. |
| Temperature | 0 | Reduce variación para tareas procedimentales. Comparación con 0,7. |
| Seed | 42 | Valor explícito para repetir; comparación con 7. |
| num_predict | 350 | Limita generación extensa, puede truncar salida. |

Diseño factorial: mismo contexto y consulta, control activado/desactivado × dos semillas × dos temperaturas, tres consultas (24 llamadas). La intervención agrupa system, few-shot y JSON; no aísla el efecto de cada componente. Las tasas comparativas reales se obtienen con `evaluate.py prompts`, no se anticipan resultados.

## 5. ML clásico
TF-IDF de n-gramas de caracteres 3–5 (`char_wb`) conserva fragmentos de palabra, tolera algunas variantes morfológicas y errores ortográficos; un pipeline ajusta vocabulario y pesos solo con datos de entrenamiento. Etiqueta multiclase: red, impresión, cuentas, correo, hardware, software. Se escoge F1 macro en validación para dar igual peso a las clases, incluso si posteriormente hay desbalance.

| Modelo | Configuración | F1 macro validación | Razón |
|---|---|---:|---|
| Dummy | clase más frecuente | 0,0476 | Referencia sin aprendizaje útil |
| Logística | C=8, max_iter=1000 | 0,8684 | Lineal, interpretable y buen rendimiento |
| Árbol | max_depth=18 | 0,4706 | Reglas no lineales, puede sobreajustar rasgos dispersos |
| MLP | 32 neuronas, LBFGS, max_iter=400 | 0,9074 | Mejor F1 de validación; mayor coste y menor interpretabilidad |

Se seleccionó MLP antes del test y se reentrenó con train+validación. La logística alcanzó 100 % en test y MLP 91,67 %. No se elige retrospectivamente con el test: convertiría el test en otro conjunto de selección. Una nueva cohorte independiente podría confirmar la logística como alternativa. La probabilidad máxima del MLP se muestra como puntuación, no como probabilidad calibrada de acierto.

## 6. Riesgos y evolución
- Pocos datos, sintéticos y equilibrados. No representan frecuencia ni diversidad real. Obtener tickets anonimizados con autorización, etiquetado doble y partición temporal sería la mejora principal.
- Control de entrada por patrones no cubre todos los ataques; la salida puede citar un fragmento correcto pero inventar un paso. Hace falta auditoría semántica y pruebas de inyección más variadas.
- Los servicios se enlazan a localhost; no exponerlos a la red sin autenticación. No hay integración con herramientas de administración ni escritura en sistemas reales.
- Evaluación en vivo pendiente: conservar fallos y medir umbral/top-k con un conjunto de desarrollo distinto al test. Las decisiones de umbral, modelo de lenguaje y tamaño de chunk son hipótesis justificadas, no resultados experimentales verificados.

## 7. Ampliación multimodal y consultas abiertas (v2.0)
| Decisión | Justificación y límites |
|---|---|
| Qwen2.5-VL:3b local | Admite imágenes y texto, permite interpretar capturas sin servicio externo. Separar lectura visual de la generación textual conserva el modelo de prompting original y permite evaluar cada paso. Puede equivocarse al leer códigos o textos pequeños. |
| PNG/JPG/WEBP, 10 MB y 25 MP | Acota consumo, comprueba formato real y convierte a RGB con máximo 1800 px por lado. Puede reducir legibilidad; recortar el error antes de subir. No se guarda la imagen de usuario. |
| Texto libre y ruta de orientación general | El manual no cubre todas las incidencias; la alternativa sería abstenerse siempre. Qwen responde con hipótesis, pide aclaraciones o rechaza fuera de IT. Se exige fuentes vacías y se señala ausencia de verificación. |
| ML de seis clases antes del RAG | Mantiene el filtro de recuperación y la evidencia experimental; la etiqueta no demuestra que la incidencia encaje en alguna clase. No se promete diagnóstico de cualquier error. |
| Nueva colección helpdeskia_v2 y recuperación 404 | Crea el índice ausente o vacío; reintenta Query API y usa búsqueda clásica si la ruta no existe. No elimina colecciones ajenas; si RAG falla, se informa explícitamente. |
| Python 3.11–3.14 x64, pandas 2.3.3 y Pillow 12.3.0 | Hay wheels para Windows 3.14; se impide compilación desde fuente. Se utiliza el lanzador disponible py o python. El entrenamiento se repite al instalar; la compatibilidad completa en Windows requiere prueba. |

## Referencias
- Ollama: https://docs.ollama.com/api/chat y https://docs.ollama.com/api/embed
- Qdrant: https://qdrant.tech/documentation/search/filtering/
- scikit-learn: https://scikit-learn.org/stable/modules/model_evaluation.html

- Modelo visual: https://ollama.com/library/qwen2.5vl:3b
- API Qdrant: https://api.qdrant.tech/api-reference/search/query-points
- Paquetes: https://pypi.org/project/pandas/2.3.3/ y https://pypi.org/project/pillow/12.3.0/
