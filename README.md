# Sistema de Comunicados "Gran Auto"

Generacion automatizada de comunicados corporativos, avisos de cumpleanos y
bienvenidas semanales para Gran Auto, con costo de infraestructura $0
(GitHub Actions + APIs con free tier).

## Estado actual

**Milestone 1 completo**: motor de renderizado en Pillow (auto-shrink,
negritas inline, vinetas, tarjetas Polaroid, balanceo de slots), con 49 tests
unitarios en verde. No requiere ninguna credencial externa.

Pendientes (milestones 2-5, ver `templates/README.md` y el plan):
integracion con Google Sheets, Gemini, Cloudinary y WhatsApp Cloud API; las
artes graficas reales en `templates/`; y los workflows de GitHub Actions.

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
templates/            Artes base (el usuario las sube aqui; ver templates/README.md)
scripts/
  smoke_test.py        Genera PNGs de muestra para validar el motor visualmente
  calibrate_slots.py    Herramienta local para medir cajas de foto de cumpleanos/bienvenidas
src/gran_auto/
  config.py             Rutas del proyecto
  theme.py               Constantes de marca (colores, paddings, tamanos por defecto)
  render/                Motor de renderizado (ver docstrings de cada modulo)
tests/render/          Suite de tests unitarios del motor
```
