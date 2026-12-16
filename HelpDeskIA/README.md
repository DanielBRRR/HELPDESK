# HelpDeskIA 3.1 | Ollama local, chat, escalado y cuentas

Proyecto integrador para Modelos de IA y Sistemas de Aprendizaje Automático. Asistente de incidencias IT en español. Admite texto libre, captura PNG/JPG/WEBP o ambos. Sin API de pago. La IA propone comprobaciones, no ejecuta acciones ni garantiza diagnósticos.

## Novedad 3.1: acceso por perfil
- **Técnico:** Daniel Andaluz, usuario `daniel.andaluz`. Elige su contraseña (mín. 10 caracteres) en la consola la primera vez que ejecutes `iniciar.bat`. No hay contraseña predeterminada.
- **Usuario:** selecciona Usuario, crea tu cuenta y accede a tus conversaciones privadas. Solo el técnico puede tomar, responder y cerrar tickets escalados.
- Para actualizar desde 3.0, sigue `LEEME_PRIMERO.txt` y conserva `runtime/`, `.venv/` y `.git/`. Ejecuta `actualizar.bat` y `iniciar.bat`.
- Las conversaciones antiguas sin propietario se conservan; solo si todas pertenecen a la misma persona, ejecuta `recuperar_chats.bat` tras registrar su cuenta. Haz copia antes de ejecutar.
- Consulta [06_Acceso_y_Roles.md](docs/06_Acceso_y_Roles.md). Las notas de versiones anteriores que indican «sin autenticación» se refieren a 3.0 o anteriores.
- Aplicación local de demostración: no expongas el puerto 8080 a internet. No se ha configurado HTTPS ni infraestructura de producción.

## Instalación en Windows
1. Extraer todo el ZIP a una carpeta nueva. Cerrar la ventana del servidor de la versión anterior; si el puerto 6333 está ocupado por otro Qdrant, comprobar `docker ps` antes de detener únicamente el contenedor antiguo del proyecto. No borrar volúmenes.
2. Instalar Python 3.11–3.14 x64 con PATH, Docker Desktop (WSL2) y Ollama. Si ya están instalados, no repetir. `winget install --id Ollama.Ollama -e` instala Ollama. Abrir Docker Desktop y comprobar `docker info`. Abrir Ollama; si no responde, ejecutar `ollama serve` en otra terminal.
3. En la carpeta HelpDeskIA, ejecutar `instalar.bat`. Crea `.venv` usando py o python, instala wheels, levanta Qdrant, descarga tres modelos, entrena ML, indexa `helpdeskia_v2` y lanza tests. Requiere internet para primera instalación y varios GB de espacio (modelo visual ~3.2 GB más modelos de texto y embeddings). RAM recomendada 16 GB; en CPU puede tardar.
4. Ejecutar `iniciar.bat`, dejar ventana abierta y visitar http://localhost:8080 tras configurar la cuenta técnica en la consola. Probar texto, imagen o ambos. No subir datos clínicos, credenciales o información confidencial.
5. Ejecutar `medir.bat` con servicios activos para obtener resultados reales y actualizar `docs/03_Medicion.md`. Completar capturas de navegador y revisar fallos antes de entregar.

## Comandos manuales (PowerShell, desde la raíz)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
docker compose up -d
ollama pull nomic-embed-text
ollama pull qwen2.5:3b
ollama pull qwen2.5vl:3b
.\.venv\Scripts\python.exe train.py
.\.venv\Scripts\python.exe agent.py index
.\.venv\Scripts\python.exe -m unittest -v tests
.\.venv\Scripts\python.exe app.py
```
En otra terminal, `ollama serve` si no está arrancado. El instalador acepta el lanzador `py` si existe. Para recrear un entorno incompatible, renombrar `.venv` a `.venv_backup` antes de instalar.

## Diagnóstico
- `py` no reconocido: el instalador selecciona `python` si existe. `python --version`.
- pandas/Meson/vswhere: se cambia a pandas 2.3.3 y se exigen paquetes binarios. Si falla, revisar la dependencia concreta y arquitectura con `python -c "import struct; print(struct.calcsize('P')*8)"`.
- Docker pipe: abrir Docker Desktop, `docker info`, comprobar WSL2. No reiniciar servicios ajenos.
- Ollama WinError 10061: abrir Ollama o `ollama serve`; `ollama list`; `Invoke-RestMethod http://localhost:11434/api/tags`.
- Qdrant 404: `Invoke-RestMethod http://localhost:6333/collections`; ` .\.venv\Scripts\python.exe agent.py index` (sin espacio inicial). La v2 repara índice ausente y usa endpoint clásico si Query API no existe. Si Qdrant falla, el agente muestra aviso y orientación sin fuentes; no equivale a RAG funcionando.
- Imagen: subir PNG/JPG/WEBP hasta 10 MB; recortar texto pequeño. Comprobar `ollama list` y modelo visual. La lectura puede ser incorrecta; contrástala.

## Arquitectura y evaluación
`app.py` HTTP local → `agent.py`: control → visión opcional (`qwen2.5vl:3b`) → ML (`results/model.joblib`) → RAG (`nomic-embed-text`, Qdrant, 100/20 palabras, top-3) → generación `qwen2.5:3b` → validación. Si falta contexto, orientación general sin fuentes; si no es IT, abstención; se mantienen alertas y trazas. El ML conserva seis categorías; su puntuación no es confianza calibrada. Los modelos se descargan en Ollama y no están en el ZIP.

`data_source.py` genera 192 tickets sintéticos; `train.py` evalúa logística, árbol y red más baseline, con separación por familias. Se selecciona por validación, no por test. Resultados históricos incluidos: red 91.67 % accuracy. El instalador reentrena con las dependencias actuales.

`evaluate.py all` ejecuta 15 casos (incluye incidencia inédita y dos con una captura sintética) y 24 experimentos de prompting (control, semillas 42/7, temperaturas 0/0.7). `evaluate.py rag` o `evaluate.py prompts` ejecutan bloques separados; `measurement.py` regenera el documento. Se guardan JSON, registros visuales y fallos en `results/`. Las pruebas unitarias originales y las nuevas de visión usan mocks para servicios externos. La evaluación real de Ollama/Qdrant/visión en Windows queda pendiente. No confundir registros visuales generados con capturas reales de navegador.

## Entrega y defensa
- `docs/Apellido_Nombre_FinEvalIA.pdf`: informe, sustituir nombre.
- `docs/02_Decisiones.md`: decisiones.
- `docs/03_Medicion.md`: métricas y batería.
- `docs/04_HelpDeskIA_Guia_Instalacion.pdf`: guía de instalación y uso v2.
- `data/`, `knowledge/`, `results/`, scripts y README: entregar en GitHub. Crear repositorio en GitHub y subir archivos; excluir `.venv`, secretos y datos sensibles. El repositorio no se ha publicado automáticamente.
- En defensa: mostrar texto típico, caso nuevo y captura; enseñar traza ML/RAG y cambiar seed/temperature. Para modificar manual, editar `knowledge/manual.json` y reindexar (no regenerar desde `knowledge_source.py` si quieres conservar cambios). Para cambiar datos, editar `data_source.py`, regenerar y reentrenar.

Referencias: https://docs.ollama.com/api/chat · https://docs.ollama.com/api/embed · https://ollama.com/library/qwen2.5vl:3b · https://api.qdrant.tech/api-reference/search/query-points · https://scikit-learn.org/stable/modules/model_evaluation.html

## Actualización de imágenes (2.0.1)
- Si ya tienes el proyecto instalado, copia los archivos del ZIP de actualización en la carpeta que contiene `agent.py`, aceptando reemplazar. Conserva `.venv`, datos, resultados y documentos. Cierra el servidor anterior antes.
- Para instalación nueva: extrae el ZIP completo, ejecuta `instalar.bat` y después `iniciar.bat`. No se distribuye `.venv`, porque los entornos virtuales de Windows no son portables.
- Si falla la visión: ejecuta `reparar_imagenes.bat`. Comprueba Ollama, su versión, descarga el modelo si falta y analiza una captura real de ejemplo, sin depender de Qdrant ni ML. No actualiza Ollama automáticamente.
- La lectura visual no se pierde si falla ML o la generación posterior. Se aceptan PNG, JPEG, WEBP, BMP, GIF y TIFF (primer fotograma/página); el navegador puede no previsualizar algunos TIFF. Ctrl+V permite pegar capturas.
- Qwen2.5-VL requiere Ollama 0.7.0 o posterior. El límite de espera de visión es 600 segundos, con contexto 4096 y descarga del modelo de memoria tras responder. La capacidad real depende del equipo. Las pruebas unitarias simulan Ollama; ejecutar la prueba real en Windows.

## Actualización 3.0: chat persistente y escalado humano
Consulta primero `LEEME_PRIMERO.txt` y `docs/05_Chat_Escalado.md`, que prevalecen sobre los apartados antiguos de la interfaz. Copia los archivos sobre tu instalación y ejecuta `actualizar.bat` sin borrar .venv ni .git. Chat persistente mediante SQLite, segundo MLP de escalado y panel técnico local. Qdrant sigue dedicado al RAG. El ticket queda en la cola local, no se notifica a un técnico externo. Los informes PDF originales describen la versión anterior; el documento 05 detalla los cambios.
