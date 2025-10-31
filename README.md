# Esteganografía LSB en BMP (Python + uv + Makefile)

Pequeña utilidad para ocultar y extraer textos en imágenes BMP usando la técnica LSB (Least Significant Bit).

Incluye:
- CLI robusto con manejo de errores
- Prefijo de longitud de 32 bits para extraer sin conocer la longitud original
- Gestión de dependencias con `uv`
- Comandos de conveniencia en `Makefile`

## Requisitos
- Python 3.9+
- macOS/Linux/Windows
- `uv` (gestor rápido de Python). Si no lo tienes, puedes instalarlo abajo.

## Instalación

1) Instalar `uv` (opcional si ya lo tienes en tu PATH):
```bash
make uv-install
# tras instalar, abre una nueva terminal o añade ~/.local/bin a tu PATH
```

2) Crear entorno virtual y sincronizar dependencias (Pillow):
```bash
make setup
```

Si prefieres sin Makefile:
```bash
uv venv
uv sync
```

## Uso rápido

### Opción A: con Makefile

- Ocultar texto en BMP:
```bash
make run-hide IMG="image/Imagen redes.bmp" OUT_IMG="image/imagen_con_poema.bmp" \
  TEXT="Érase una viejecita Sin nadita que comer Sino carnes, frutas, dulces, Tortas, huevos, pan y pez."
```

- Extraer texto (con prefijo de 32 bits, no necesitas longitud):
```bash
make run-extract OUT_IMG="image/imagen_con_poema.bmp" OUT_TXT="poema_extraido.txt"
```

- Extraer y mostrar por consola (sin archivo):
```bash
make run-extract OUT_IMG="image/imagen_con_poema.bmp" OUT_TXT=
```

- Modo legado (si conoces longitud en caracteres):
```bash
make run-extract OUT_IMG="image/imagen_con_poema.bmp" LEN_CHARS=123 OUT_TXT="poema_extraido.txt"
```

### Opción B: directamente con Python

Activar el venv (si usaste `uv venv`):
```bash
. .venv/bin/activate   # macOS/Linux
```

- Ocultar:
```bash
python main.py hide --image "image/Imagen redes.bmp" --out "image/imagen_con_poema.bmp" \
  --text "Érase una viejecita Sin nadita que comer Sino carnes, frutas, dulces, Tortas, huevos, pan y pez."
# o
python main.py hide --image "image/Imagen redes.bmp" --out "image/imagen_con_poema.bmp" \
  --file poema.txt
```

- Extraer (prefijo 32 bits):
```bash
python main.py extract --image "image/imagen_con_poema.bmp" --out poema_extraido.txt
```

- Extraer (modo legado con longitud en caracteres):
```bash
python main.py extract --image "image/imagen_con_poema.bmp" --length-chars 123 --out poema_extraido.txt
```

## Notas técnicas
- Codificación: Se usa UTF-8 para soportar acentos y emojis.
- Formato: Se guarda siempre como BMP para evitar compresión con pérdida.
- Capacidad: Cada píxel aporta 3 bits (R,G,B). Capacidad total ≈ `ancho * alto * 3` bits.
- Encabezado: Se anteponen 32 bits (entero sin signo) con la longitud en bytes del mensaje. Esto permite extraer sin conocer la longitud original.

## Manejo de errores (resumen)
- Verificaciones al abrir/guardar archivos y al convertir la imagen.
- Cálculo de capacidad: si el mensaje no cabe, se informa capacidad vs requerida.
- Decodificación: se intenta `UTF-8`. En modo legado podría no decodificar bien textos no ASCII.

## Ver el BMP en hexadecimal

### Línea de comandos
- Vista clásica con offsets y ASCII:
```bash
hexdump -C "image/imagen_con_poema.bmp" | less
```
- Solo cabecera:
```bash
hexdump -C -n 64 "image/imagen_con_poema.bmp"
```
- Con `xxd` (si disponible):
```bash
xxd -g 1 "image/imagen_con_poema.bmp" | less
```

### nvim (modo hex editable)
1. Abrir nvim:
```bash
nvim "image/imagen_con_poema.bmp"
```
2. Dentro de nvim, convertir a hex:
```vim
:e ++bin
:%!xxd
```
3. Editar y volver a binario antes de guardar:
```vim
:%!xxd -r
:w
```

### Cursor / VS Code
- Instala la extensión "Hex Editor" → clic derecho en el archivo → "Open With..." → "Hex Editor".
- Alternativa: genera un volcado y ábrelo como texto:
```bash
hexdump -C "image/imagen_con_poema.bmp" > image/imagen_con_poema.hex.txt
```

## Preguntas frecuentes
- ¿Por qué BMP? Para evitar pérdidas por compresión típicas de JPG.
- ¿Puedo usar PNG? Técnicamente sí, pero cuida no usar compresión con pérdida y ten en cuenta metadatos.
- ¿Soporta binarios? El CLI actual está orientado a texto UTF-8. Puedes adaptarlo para leer/escribir bytes arbitrarios.

## Desarrollo
- Ejecutar ayuda de Makefile:
```bash
make help
```
- Sincronizar dependencias:
```bash
make sync
```
- Limpiar artefactos:
```bash
make clean
```

## Licencia
Uso personal/educativo. Ajusta según tus necesidades.
