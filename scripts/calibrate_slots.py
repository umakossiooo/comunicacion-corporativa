"""Herramienta LOCAL para que el administrador mida las cajas de foto de las
artes de cumpleanos/bienvenidas y genere/actualice slots_config.json.

No corre en GitHub Actions (requiere entorno grafico local).

Modo overlay (lectura a ojo):
    python scripts/calibrate_slots.py overlay --template templates/bienvenidas/arte_n4.png --step 100

Modo wizard (clic en las esquinas de cada slot, escribe el JSON automaticamente):
    python scripts/calibrate_slots.py wizard --template templates/bienvenidas/arte_n4.png --slots 4 --write
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw


def cmd_overlay(args: argparse.Namespace) -> None:
    template_path = Path(args.template)
    image = Image.open(template_path).convert("RGB")
    draw = ImageDraw.Draw(image)
    w, h = image.size
    step = args.step

    for x in range(0, w, step):
        draw.line((x, 0, x, h), fill="#FF00FF", width=1)
        draw.text((x + 4, 4), str(x), fill="#FF00FF")
    for y in range(0, h, step):
        draw.line((0, y, w, y), fill="#FF00FF", width=1)
        draw.text((4, y + 4), str(y), fill="#FF00FF")

    output_path = template_path.with_name(f"{template_path.stem}_grid{template_path.suffix}")
    image.save(output_path)
    print(f"Rejilla de calibracion guardada en: {output_path}")
    print("Abre el archivo en un visor de imagenes y lee las coordenadas aproximadas de cada slot.")


def _run_wizard(template_path: Path, n_slots: int) -> list[dict]:
    import tkinter as tk

    image = Image.open(template_path).convert("RGB")
    from PIL import ImageTk

    root = tk.Tk()
    root.title(f"Calibracion de {n_slots} slots — {template_path.name}")

    max_display_w = 1400
    scale = min(1.0, max_display_w / image.width)
    display_image = image.resize((round(image.width * scale), round(image.height * scale)))
    photo = ImageTk.PhotoImage(display_image)

    canvas = tk.Canvas(root, width=display_image.width, height=display_image.height)
    canvas.pack()
    canvas.create_image(0, 0, anchor="nw", image=photo)

    instructions = tk.Label(
        root,
        text=f"Slot 1/{n_slots}: haz clic en la esquina SUPERIOR-IZQUIERDA de la foto",
    )
    instructions.pack()

    clicks: list[tuple[int, int]] = []
    slots: list[dict] = []

    def on_click(event: "tk.Event") -> None:
        real_x = round(event.x / scale)
        real_y = round(event.y / scale)
        clicks.append((real_x, real_y))
        canvas.create_oval(event.x - 3, event.y - 3, event.x + 3, event.y + 3, fill="red")

        if len(clicks) % 2 == 1:
            slot_num = len(clicks) // 2 + 1
            instructions.config(text=f"Slot {slot_num}/{n_slots}: haz clic en la esquina INFERIOR-DERECHA")
        else:
            (x1, y1), (x2, y2) = clicks[-2], clicks[-1]
            slot_index = len(slots)
            slots.append({
                "index": slot_index,
                "x_foto": min(x1, x2),
                "y_foto": min(y1, y2),
                "w_foto": abs(x2 - x1),
                "h_foto": abs(y2 - y1),
            })
            if len(slots) == n_slots:
                instructions.config(text="Listo. Cierra esta ventana para continuar.")
            else:
                next_slot = len(slots) + 1
                instructions.config(text=f"Slot {next_slot}/{n_slots}: haz clic en la esquina SUPERIOR-IZQUIERDA")

    canvas.bind("<Button-1>", on_click)
    root.mainloop()

    if len(slots) != n_slots:
        raise SystemExit(f"Se cerro la ventana antes de completar los {n_slots} slots (se registraron {len(slots)}).")

    return slots


def cmd_wizard(args: argparse.Namespace) -> None:
    template_path = Path(args.template)
    n_slots = args.slots

    slots = _run_wizard(template_path, n_slots)

    with Image.open(template_path) as img:
        canvas_w, canvas_h = img.size

    variant_entry = {
        "file": template_path.name,
        "canvas": {"w": canvas_w, "h": canvas_h},
        "slots": slots,
    }

    print(json.dumps({str(n_slots): variant_entry}, indent=2, ensure_ascii=False))

    if not args.write:
        print("\n(No se escribio nada: pasa --write para guardar directamente en slots_config.json)")
        return

    config_path = template_path.parent / "slots_config.json"
    config = {"variants": {}}
    if config_path.exists():
        config = json.loads(config_path.read_text(encoding="utf-8"))
        config.setdefault("variants", {})

    config["variants"][str(n_slots)] = variant_entry
    config_path.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nGuardado en: {config_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subparsers = parser.add_subparsers(dest="command", required=True)

    overlay_parser = subparsers.add_parser("overlay", help="Genera una rejilla de coordenadas sobre la imagen")
    overlay_parser.add_argument("--template", required=True, help="Ruta a la imagen base")
    overlay_parser.add_argument("--step", type=int, default=100, help="Espaciado de la rejilla en px (default: 100)")
    overlay_parser.set_defaults(func=cmd_overlay)

    wizard_parser = subparsers.add_parser("wizard", help="Ventana interactiva para medir cada slot con clics")
    wizard_parser.add_argument("--template", required=True, help="Ruta a la imagen base")
    wizard_parser.add_argument("--slots", type=int, required=True, help="Numero de slots de foto en esta variante")
    wizard_parser.add_argument("--write", action="store_true", help="Escribe el resultado en slots_config.json")
    wizard_parser.set_defaults(func=cmd_wizard)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
