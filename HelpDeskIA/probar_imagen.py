"""Prueba real de Ollama, independiente de Qdrant y del modelo ML."""
import base64,sys
from agent import ROOT,VISION,OLLAMA,inspect_image,VisionError

def main():
 path=ROOT/'data/imagenes/impresora.png'
 if len(sys.argv)>1:
  from pathlib import Path
  path=Path(sys.argv[1])
 print(f'Modelo visual: {VISION} | {OLLAMA}',flush=True)
 print(f'Analizando {path.name}...',flush=True)
 try:
  print(inspect_image(base64.b64encode(path.read_bytes()).decode('ascii')),flush=True)
  print('Ollama ha devuelto texto de la imagen. Comprueba que coincide con la captura.',flush=True)
  return 0
 except (OSError,ValueError,VisionError) as e:
  print(f'ERROR: {e}',file=sys.stderr,flush=True);return 1
if __name__=='__main__':sys.exit(main())
