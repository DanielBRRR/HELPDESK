> Nota de versión: este documento describe la implementación de 3.0. Desde 3.1 hay autenticación y permisos en el servidor; consulta 06_Acceso_y_Roles.md.

# HelpDeskIA 3.0 — Historial y escalado humano

## Diseño
- Tres modelos de Ollama (texto Qwen, visión Qwen VL y Nomic para embeddings).
- Clasificador de incidencias original (`results/model.joblib`): red neuronal MLP seleccionada mediante validación en los resultados históricos; el script de instalación vuelve a comparar modelos.
- Nueva red MLP de 32 neuronas (`results/escalation_model.joblib`) para intención: normal, humano, enfado y sin_resolver. Convierte texto a TF-IDF de n-gramas de caracteres 3–5. Modelo independiente para no cambiar las seis categorías del RAG.
- Datos sintéticos propios: 128 frases de entrenamiento y 40 de prueba, en `data/escalation_intents.csv`. Métricas reproducibles en `results/escalation_metrics.json`. La prueba histórica incluida obtuvo 36/40 aciertos (90 % de exactitud). Es una muestra pequeña de frases creadas manualmente, no una evaluación con usuarios reales. No es una probabilidad calibrada de acierto.
- `escalation.py`: reglas explícitas de detección y MLP como respaldo (umbral de puntuación 0,78, heurístico). Respeta negaciones sencillas y evita tratar la primera descripción del fallo como un intento fallido. La detección no es perfecta; el botón de escalado siempre está disponible durante la atención IA.
- `chat.py`: orquestador. Control de intención antes de invocar Ollama. Incidencia sin resolver tras recibir ayuda, petición explícita, enfado, respuesta de IA que pide técnico, fallo del agente o dos respuestas consecutivas sin solución documentada/aclaración generan ticket. Se asigna prioridad alta al enfado como decisión de laboratorio, no como prioridad clínica ni técnica real.
- `agent.py`: sigue usando visión, clasificación de incidencias, RAG y validación de fuentes. Ahora admite historial acotado y contexto de usuarios anteriores. La generación puede indicar `requiere_humano`. Una propuesta con fuentes no equivale a una resolución; se requiere confirmación del usuario o cierre técnico.
- `chat_store.py`: SQLite (Python estándar, sin servidor adicional) guarda conversaciones, mensajes, trazas, lecturas de imagen, tickets, prioridad, asignación y estados. Archivo `runtime/helpdesk.sqlite3`. Qdrant queda separado para indexación y búsqueda del manual. La base operativa sigue funcionando si Qdrant u Ollama no están disponibles. No hay entrenamiento automático con los chats.
- `app.py`: API REST local. `/api/chats`, `/api/chats/<id>/send`, `/api/tickets`, acciones accept/reply/close. Se conserva `/api/answer` para compatibilidad con las pruebas originales.
- `index.html`: interfaz conversacional con historial, mensajes, adjuntos por archivo o Ctrl+V, traza, botones de escalado y panel técnico.

## Flujo
Usuario → chat + historial → detección de intención → si escalado: ticket persistente, pausa de IA → técnico toma, responde y cierra.
En caso normal: visión opcional → MLP de categoría → Nomic/Qdrant → Qwen → validación → evaluación del escalado → guardar respuesta.
Al entrar en estado humano, los nuevos mensajes se guardan para el técnico; no se llama a la IA. Un chat cerrado no admite más mensajes; se abre otro.

## Persistencia y seguridad
El servidor está ligado a 127.0.0.1:8080. Historial compartido solo en la instalación local, sin cuentas ni autenticación. El panel técnico está pensado para demostración, no para despliegue multiusuario. No se guardan bytes de las imágenes; sí el indicador de adjunto y la descripción que devuelve el modelo. No se borran chats al cambiar de pestaña o reiniciar. No se envían correos ni avisos externos, ni se abre una incidencia en un sistema corporativo: el ticket se guarda localmente hasta que un técnico lo toma manualmente. Para uso profesional se necesitarían autenticación, permisos por rol, privacidad y retención, gestión de identidades, notificaciones e integración autorizada con el sistema de tickets.

No subir datos de pacientes ni credenciales. `runtime/` está excluido de Git. Para respaldar la base, cerrar el servidor y copiar la carpeta runtime.

## Validación
Las 21 pruebas originales y 16 nuevas (37 en total) se conservan; las de chat verifican persistencia, contexto, escalado antes de consultar Ollama, prioridad, fallos repetidos, flujo técnico y el tratamiento de imágenes. Las pruebas que dependen de Ollama/Qdrant emplean respuestas simuladas. El entorno de ejecución real Windows y los modelos Ollama siguen pendientes de validación en el equipo del usuario.
