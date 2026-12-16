# HelpDeskIA 3.1 — Cuentas, autenticación y permisos

## Perfiles
| Funcionalidad | Usuario registrado | Técnico Daniel Andaluz |
|---|---|---|
| Inicio de sesión | Cuenta personal | `daniel.andaluz` |
| Registro desde la web | Sí | No, cuenta reservada |
| Chat con la IA y adjuntar capturas | Sí | No |
| Historial | Solo conversaciones propias | Solo conversaciones escaladas |
| Pedir atención humana | Sí | No |
| Consultar cola, tomar tickets, responder y cerrar | No | Sí |

La contraseña del técnico se establece localmente en la consola, al primer arranque. No se distribuye contraseña fija. La identidad de la respuesta técnica se obtiene de la sesión, no de un nombre que el navegador pueda modificar.

## Flujo y componentes
1. `index.html` presenta el login, registro de usuarios y las dos áreas de trabajo.
2. `app.py` expone las rutas HTTP, verifica sesión, rol y propiedad del chat antes de acceder al contenido.
3. `auth.py` valida credenciales y crea sesiones revocables. Las contraseñas usan PBKDF2-HMAC-SHA256 (600 000 iteraciones) con sal aleatoria de 16 bytes; las sesiones utilizan tokens aleatorios de 32 bytes cuyo hash se conserva en SQLite. Cookie HttpOnly, SameSite=Strict, duración de 12 h; cierre de sesión invalida el token. Hay límites de intentos en memoria.
4. `chat_store.py` mantiene las tablas accounts, sessions, chats, messages y tickets en runtime/helpdesk.sqlite3. chats.owner_id referencia la cuenta propietaria. El técnico puede abrir conversaciones con ticket, no chats privados no escalados.
5. `chat.py`, `agent.py`, Qdrant, Ollama y el MLP de escalado conservan el flujo de 3.0. Qdrant recupera documentación relevante; SQLite es el almacén transaccional de historial, tickets y cuentas. No se reentrena la red neuronal con el mero hecho de registrar un usuario.
6. Si el usuario pide un humano, se muestra frustrado o la IA no puede resolver el problema, el escalado crea un ticket que aparece en el panel técnico. El usuario sigue la conversación desde su cuenta; el ticket pasa por pendiente, en atención y cerrado. No se envían correos ni avisos externos automáticamente.

## Migración y recuperación
La actualización añade owner_id sin eliminar las conversaciones ni los tickets anteriores. Las conversaciones antiguas no tienen propietario conocido: quedan sin asignar y no se muestran automáticamente a cuentas nuevas. Los tickets ya escalados siguen disponibles al técnico. `recuperar_chats.bat` permite al administrador local asignar **todos** esos chats sin propietario a un único usuario, previa confirmación expresa. Debe usarse únicamente cuando todos le pertenecen. Haz copia con el servidor cerrado. `restablecer_tecnico.bat` permite elegir otra contraseña del técnico e invalida sus sesiones.

## Validación y límites
- `python -m unittest -v tests tests_chat tests_auth`: 53 pruebas (37 previas + 16 de acceso); pruebas de API HTTP real sobre SQLite temporal y Ollama simulado. Las pruebas de autenticación reducen las iteraciones de PBKDF2 solo en el entorno de test para acelerar su ejecución.
- Se verifica la separación entre cuentas, imposibilidad de registrarse como técnico, autenticación, persistencia tras nuevo inicio de sesión, expiración y cierre, permisos sobre tickets, identidad del técnico y migración.
- JavaScript comprobado sintácticamente. No se ha ejecutado la interfaz gráfica en un navegador real ni Ollama/Docker/PowerShell en Windows en el entorno de validación.
- Aplicación académica local ligada a 127.0.0.1, sin HTTPS ni recuperación de contraseña de usuarios desde la web, no adecuada como servicio clínico o público. Para producción harían falta HTTPS, un servidor y base de datos gestionados, auditoría, políticas de altas y contraseñas y revisión de seguridad.
- Mantener runtime/ fuera de GitHub. No introducir contraseñas de otros sistemas ni datos clínicos en el chat. La base SQLite no está cifrada en disco: proteger el equipo y sus copias de seguridad.
