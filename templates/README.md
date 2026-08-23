# Plantillas graficas

## `templates/comunicados/`

Un JPG por cada clave del JSON maestro de coordenadas
(`coordinates/comunicados_coordinates.json`), organizado por categoria:

```
comunicados/
  reclutamiento_interno/12-01.jpg ... 12-12.jpg   (las 12 comparten la misma caja de contenido)
  eventos_internos/01.jpg ... 04.jpg
  rifas/campana_informativa.jpg, servicios_disponibles.jpg, sorteo.jpg
  campanas_salud/01.jpg ... 06.jpg                (06 sin coordenadas todavia)
  fechas_especiales/01.jpg ... 08.jpg
  hoja_membretada/01.jpg, 02.jpg
  extras/base.jpg, general.jpg, 1.jpg ... 5.jpg
  rotacion_interna/01.jpg ... 05.jpg              (sin coordenadas todavia)
  frases_motivacionales/12-01.jpg ... 12-12.jpg   (sin coordenadas todavia)
```

Las categorias marcadas "sin coordenadas todavia" tienen las artes organizadas
pero no aparecen en `comunicados_coordinates.json` — agregalas ahi cuando
tengas la caja de contenido medida (mismo formato `{x, y, w, h}` que las demas).

## `templates/cumpleanos_dia/`, `templates/cumpleanos_mes/`, `templates/bienvenidas/`

Cada mes tiene su propia arte (12 disenos distintos para cumpleanos, uno por
mes) en dos variantes:

- `cumpleanos_dia/<mes>/nNN.jpg`: usada cuando se anuncia el cumpleanos de un
  dia especifico (lleva numero de dia).
- `cumpleanos_mes/<mes>/nNN.jpg`: roster de todos los cumpleanos del mes, sin
  numero de dia.
- `bienvenidas/nNN.jpg`: una sola familia de artes (no varia por mes).

`NN` es el numero de personas que caben en esa variante (`n01.jpg` a
`n10.jpg`, balanceado segun `render/batching.py`). **El nombre del archivo
debe coincidir con el numero de fotos que realmente caben en esa arte** — el
sistema lo verifica automaticamente en cada render (ver mas abajo) y falla
con un error claro si no coincide, en vez de desalinear fotos silenciosamente.

### Deteccion automatica de slots (sin calibracion manual)

El motor NO usa un archivo de configuracion con coordenadas medidas a mano.
En su lugar, `render/slot_detection.py` analiza la imagen en el momento de
renderizar:

1. Busca bloques de color blanco puro (`#FFFFFF`) solidos y suficientemente
   grandes -> esa es la caja exacta de cada foto.
2. Desde el borde de cada foto, camina hacia afuera hasta detectar el cambio
   de color que marca el borde real de la tarjeta Polaroid (el marco gris
   `~#EFEFEF` alrededor) -> esa es la tarjeta completa, usada para acotar
   verticalmente el nombre/puesto sin que se salgan de la tarjeta.
3. Ordena los slots en orden de lectura (fila por fila, izquierda a derecha).

Esto significa que **cualquier arte nueva que sigas subiendo solo necesita
respetar la convencion de foto=blanco puro** — no hay que medir ni configurar
nada aparte. Para revisar visualmente que la deteccion quedo bien en una
plantilla nueva:

```
python scripts/preview_detection.py templates/bienvenidas/n04.jpg
```

Esto genera un PNG en `var/preview/` con la caja de foto en verde y la
tarjeta completa en rojo sobre la plantilla, para inspeccion rapida.

## `templates/assets/logos/`

Logos de marca (con y sin fondo, blanco/negro/color) usados como recursos
auxiliares, no como plantillas de comunicado.

## `reference/`

Archivos de referencia que no son plantillas (ej. el Excel de prueba de datos
de empleados para cumpleanos), fuera de `templates/` a proposito.
