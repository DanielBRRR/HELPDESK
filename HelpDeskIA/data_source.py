"""Corpus original sintético, sin datos personales. Grupos de síntomas separados."""
import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CASES={
'red': [
['No tengo conexión a Internet','La red inalámbrica se desconecta','El wifi no conecta','El portátil pierde la conexión wifi'],
['El cable Ethernet no da conexión','No hay enlace de red por cable','La conexión LAN no funciona','El puerto de red no tiene enlace'],
['No resuelve nombres de servidores','El DNS no responde','No abre webs por nombre','El servidor DNS falla'],
['La VPN no conecta','Error al iniciar el túnel VPN','La conexión remota VPN se corta','No puedo establecer la VPN'],
['El equipo no recibe dirección IP','La IP empieza por 169.254','El DHCP no asigna dirección','No se obtiene IP automática'],
['La red va muy lenta','Internet tarda mucho en cargar','La conexión tiene mucha latencia','La navegación por la red es lenta'],
['No llego a la carpeta compartida por red','El recurso de red no responde','No accedo al servidor de archivos por red','La unidad de red está desconectada'],
['No puedo navegar aunque estoy conectado','El wifi indica sin Internet','La conexión a Internet no funciona aunque hay wifi','La red aparece conectada pero no navega']],
'impresion':[
['La impresora está sin conexión','La impresora aparece offline','Windows muestra impresora desconectada','No puedo imprimir porque sale fuera de línea'],
['Los trabajos se quedan en la cola de impresión','La cola de impresora está atascada','No salen los documentos de la cola','La impresión permanece pendiente'],
['Sale papel atascado en la impresora','La impresora indica atasco','El papel no avanza al imprimir','Hay una hoja atrapada en la impresora'],
['La impresión sale con rayas','La impresora deja manchas en el papel','Los documentos salen borrosos','Las páginas impresas tienen mala calidad'],
['No encuentro el controlador de la impresora','Falla el driver de impresión','No se instala la impresora','Windows pide un controlador para imprimir'],
['La impresora imprime en tamaño incorrecto','Las etiquetas salen desplazadas','El formato de papel de impresión es incorrecto','Las etiquetas no encajan al imprimir'],
['No salen las páginas al enviar a imprimir','La impresora recibe trabajos pero no imprime','Pulso imprimir y no sale papel','El documento no llega a la impresora'],
['La impresora muestra tóner bajo','No queda tinta para imprimir','La impresión sale en blanco por falta de consumible','El cartucho de la impresora está agotado']],
'cuentas':[
['No recuerdo mi contraseña de Windows','He olvidado la clave de acceso','Necesito restablecer mi contraseña','No puedo entrar con mi contraseña'],
['Mi usuario está bloqueado','La cuenta se bloqueó al iniciar sesión','El sistema dice cuenta bloqueada','No puedo acceder por bloqueo de usuario'],
['Mi contraseña ha caducado','El sistema pide cambiar clave vencida','La clave de acceso expiró','No puedo entrar porque la contraseña está caducada'],
['No tengo permisos para una carpeta','Acceso denegado a un recurso con mi usuario','Mi cuenta carece de permisos','Necesito autorización para acceder a archivos'],
['El código MFA no llega','No recibo el código de doble factor','Falla la autenticación multifactor','El segundo factor no funciona'],
['Necesito una cuenta nueva','Solicito alta de usuario','Hay que crear una cuenta corporativa','Necesito credenciales de un nuevo empleado'],
['No entra mi usuario en el dominio','Las credenciales de dominio son rechazadas','Mi cuenta corporativa no inicia sesión','El inicio de sesión de dominio falla'],
['Me piden autenticarme continuamente','Mi sesión se cierra al validar credenciales','El inicio de sesión solicita contraseña varias veces','La cuenta pide volver a iniciar sesión']],
'correo':[
['Outlook no recibe correos','No llegan mensajes a mi buzón','El correo entrante no se sincroniza','No aparecen emails nuevos en Outlook'],
['No puedo enviar correos','Los mensajes se quedan en bandeja de salida','El envío de email falla','Outlook no manda mensajes'],
['El buzón de correo está lleno','No queda espacio en mi buzón','Outlook avisa de cuota superada','Mi correo tiene almacenamiento agotado'],
['No aparece el calendario de Outlook','No veo las citas de correo','Mi calendario de Outlook no sincroniza','Faltan reuniones en el calendario'],
['No puedo abrir un adjunto de correo','Outlook bloquea el archivo adjunto','El email no descarga adjuntos','No abre el documento adjunto del mensaje'],
['Mi firma de correo no aparece','Outlook no incluye mi firma','La firma de los emails desapareció','No sale la firma al redactar correo'],
['El correo no se actualiza','Los mensajes de Outlook están antiguos','La bandeja de entrada no refresca','Outlook muestra correos desactualizados'],
['El correo vuelve con error de entrega','Un email rebota al destinatario','Recibo aviso de mensaje no entregado','Outlook devuelve error al enviar correo']],
'hardware':[
['El ordenador no enciende','El PC no responde al botón de encendido','No hay luz de alimentación del equipo','El portátil no arranca al pulsar encendido'],
['La pantalla no da imagen','El monitor se queda negro','No hay señal en el monitor','La pantalla externa no muestra nada'],
['El teclado no funciona','No responden las teclas','El teclado USB no escribe','No puedo escribir con el teclado'],
['El ratón no mueve el cursor','El mouse no responde','El puntero se queda quieto','El ratón USB no funciona'],
['La batería del portátil no carga','El cargador no carga la batería','El portátil no recibe alimentación de carga','La batería se agota aunque está enchufado'],
['El ordenador se calienta mucho','El ventilador hace mucho ruido','El equipo tiene temperatura elevada','El portátil se sobrecalienta'],
['El equipo se apaga de repente','El ordenador pierde alimentación','El PC se corta sin aviso','El portátil se apaga solo'],
['El monitor parpadea','La imagen del monitor desaparece intermitentemente','La pantalla muestra destellos','La pantalla externa pierde señal a ratos']],
'software':[
['Una aplicación se cierra sola','El programa se bloquea al abrir','Una app se congela','El software deja de responder'],
['No puedo instalar una aplicación','El instalador de un programa falla','La instalación de software da error','No se completa la instalación de la app'],
['Windows no instala actualizaciones','Falla Windows Update','La actualización del sistema se queda parada','No se aplican los parches de Windows'],
['El navegador se bloquea','Edge se cierra al abrir pestañas','Chrome deja de responder','El navegador no abre correctamente'],
['No puedo abrir archivos PDF','El lector PDF falla','La aplicación de PDF no abre documentos','El visor de PDF se cierra'],
['Un programa muestra error de licencia','La aplicación pide activar licencia','El software indica licencia vencida','No puedo usar la app por activación'],
['El programa tarda mucho al arrancar','La aplicación abre muy lentamente','El software se queda cargando','La app tarda demasiado en abrir'],
['El sistema muestra error al actualizar una aplicación','El programa no termina de actualizarse','La actualización de la app falla','No puedo instalar la nueva versión del software']]
}
def main():
 p=ROOT/'data'/'tickets.csv'; p.parent.mkdir(exist_ok=True)
 with p.open('w',encoding='utf-8',newline='') as f:
  w=csv.writer(f); w.writerow(['id','texto','categoria','grupo','split','origen'])
  for cat,groups in CASES.items():
   for i,group in enumerate(groups):
    split='train' if i<5 else 'validation' if i==5 else 'test'
    for j,t in enumerate(group): w.writerow([f'{cat}-{i}-{j}',t,cat,f'{cat}-{i}',split,'sintetico_redaccion_manual'])
if __name__=='__main__': main()
