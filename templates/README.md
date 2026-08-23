# Plantillas graficas

Esta carpeta esta vacia por ahora — aqui es donde suben las artes base reales
de Gran Auto. El motor de renderizado (`src/gran_auto/render/`) ya esta
construido y probado con lienzos sinteticos; en cuanto existan los archivos
descritos abajo, se puede renderizar sobre las artes reales sin cambiar codigo.

## `templates/comunicados/`

Un PNG por cada clave del JSON maestro de coordenadas
(`coordinates/comunicados_coordinates.json`), organizado por categoria:

```
comunicados/
  reclutamiento_interno/12-01.png
  eventos_internos/01.png
  eventos_internos/02.png
  eventos_internos/03.png
  eventos_internos/04.png
  rifas/campana_informativa.png
  rifas/sorteo.png
  rifas/servicios_disponibles.png
  campanas_salud/01.png ... 05.png
  fechas_especiales/01.png ... 08.png
  hoja_membretada/01.png
  hoja_membretada/02.png
  extras/base.png
  extras/1.png ... 5.png
```

El nombre de archivo debe coincidir exactamente con la clave del JSON
(ej. `eventos_internos/03.png` para la entrada `"eventos_internos"."03"`).

## `templates/cumpleanos_mes/`, `templates/cumpleanos_dia/`, `templates/bienvenidas/`

Cada carpeta contiene las artes multi-slot (1 a 10 personas) y un
`slots_config.json` que describe, por variante, el archivo de arte, las
dimensiones de lienzo esperadas y la caja de cada foto. Ejemplo de
`slots_config.json` para una variante de 4 personas:

```json
{
  "variants": {
    "4": {
      "file": "arte_n4.png",
      "canvas": { "w": 4096, "h": 4096 },
      "slots": [
        { "index": 0, "x_foto": 300,  "y_foto": 900, "w_foto": 900, "h_foto": 900 },
        { "index": 1, "x_foto": 1300, "y_foto": 900, "w_foto": 900, "h_foto": 900 },
        { "index": 2, "x_foto": 2300, "y_foto": 900, "w_foto": 900, "h_foto": 900 },
        { "index": 3, "x_foto": 3300, "y_foto": 900, "w_foto": 900, "h_foto": 900 }
      ]
    }
  }
}
```

`cumpleanos_mes/` y `cumpleanos_dia/` ademas aceptan un campo opcional
`posicion_numero_dia` por variante (caja donde se inyecta el numero del dia
en ExtraBold). `bienvenidas/` no lo usa.

No es necesario llenar las 10 variantes desde el dia uno — el sistema falla
con un mensaje claro solo cuando necesita una N que todavia no este
configurada.

### Como medir las cajas de foto

Usa `scripts/calibrate_slots.py` (herramienta local, no corre en GitHub
Actions):

```
# Rejilla de coordenadas para leer a ojo
python scripts/calibrate_slots.py overlay --template templates/bienvenidas/arte_n4.png --step 100

# Asistente interactivo: clic en las esquinas de cada slot, escribe el JSON
python scripts/calibrate_slots.py wizard --template templates/bienvenidas/arte_n4.png --slots 4 --write
```
