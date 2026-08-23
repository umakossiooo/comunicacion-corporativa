# Sistema de Comunicados "Gran Auto"

Generacion automatizada de comunicados corporativos, avisos de cumpleanos y
bienvenidas semanales para Gran Auto, con costo de infraestructura $0
(GitHub Actions + APIs con free tier).

## Estado actual

**Milestone 1 completo**: motor de renderizado en Pillow (auto-shrink,
negritas inline, vinetas, tarjetas Polaroid) con deteccion automatica de
slots de foto por analisis de color (sin calibracion manual), y las artes
reales de Gran Auto ya organizadas en `templates/` (comunicados, cumpleanos
por mes, bienvenidas). 65 tests unitarios en verde. No requiere ninguna
credencial externa.

Pendientes (milestones 2-5, ver `templates/README.md` y el plan):
integracion con Google Sheets, Gemini, Cloudinary y WhatsApp Cloud API; los
workflows de GitHub Actions; y coordenadas de contenido para
`campanas_salud/06`, `rotacion_interna` y `frases_motivacionales` (categorias
nuevas sin delimitacion de texto todavia).

## Requisitos

- Python 3.10+
- Las fuentes Poppins ya estan incluidas en `fonts/` (SIL Open Font License).

## Instalacion

```
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

## Correr los tests

```
pytest
```

## Ver el motor de renderizado en accion

Sin necesitar ninguna arte real, genera ejemplos visuales sobre lienzos
sinteticos:

```
python scripts/smoke_test.py
```

Los PNG resultantes se guardan en `var/smoke_test/` (ignorado por git).

## Estructura del proyecto

```
coordinates/          JSON maestro de coordenadas de los comunicados
fonts/                Poppins Regular/Bold/ExtraBold (tipografia institucional)
templates/            Artes reales de Gran Auto (ver templates/README.md)
reference/             Archivos de referencia que no son plantillas (ej. Excel de prueba de Sheets)
scripts/
  smoke_test.py         Genera PNGs de muestra para validar el motor visualmente (lienzos sinteticos)
  preview_detection.py  Dibuja las cajas detectadas sobre una plantilla real para inspeccion visual
src/gran_auto/
  config.py             Rutas del proyecto
  theme.py               Constantes de marca (colores, paddings, tamanos por defecto)
  render/                Motor de renderizado (ver docstrings de cada modulo, incluye slot_detection.py)
tests/render/          Suite de tests unitarios del motor
```

Nota: `templates/` pesa ~500MB (artes en alta resolucion) — al hacer el
primer `git push` a un remoto puede tardar un poco mas de lo usual; ningun
archivo individual se acerca al limite de 100MB de GitHub.
