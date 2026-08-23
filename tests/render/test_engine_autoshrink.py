from PIL import Image, ImageDraw

from gran_auto.render.engine import BoxGeometry, TextBoxStyle, fit_font_size, fit_single_line_font_size, render_text_box


def test_short_text_uses_max_font_size(font_manager):
    box = BoxGeometry(x=0, y=0, w=2000, h=2000)
    style = TextBoxStyle(max_font_size=80, min_font_size=20)
    size, lines, overflowed = fit_font_size("Hola", box, style, font_manager)
    assert size == 80
    assert not overflowed


def test_long_text_shrinks_to_fit_small_box(font_manager):
    long_text = "Este es un comunicado bastante largo. " * 4
    box = BoxGeometry(x=0, y=0, w=500, h=300)
    style = TextBoxStyle(max_font_size=80, min_font_size=20)
    size, lines, overflowed = fit_font_size(long_text, box, style, font_manager)
    assert size < 80
    assert not overflowed


def test_extremely_long_text_in_tiny_box_overflows_gracefully(font_manager):
    long_text = "palabra " * 500
    box = BoxGeometry(x=0, y=0, w=100, h=60)
    style = TextBoxStyle(max_font_size=80, min_font_size=20)
    size, lines, overflowed = fit_font_size(long_text, box, style, font_manager)
    assert size == 20
    assert overflowed is True


def test_render_text_box_does_not_raise_on_overflow(font_manager):
    long_text = "palabra " * 500
    canvas = Image.new("RGB", (400, 300), "white")
    draw = ImageDraw.Draw(canvas)
    box = BoxGeometry(x=10, y=10, w=100, h=60)
    style = TextBoxStyle(max_font_size=80, min_font_size=20, on_overflow="clip_ellipsis")
    result = render_text_box(draw, long_text, box, style, font_manager)
    assert result.overflowed is True
    assert result.lines_rendered > 0


def test_render_text_box_with_bold_and_bullets_smoke(font_manager):
    text = "Titulo del comunicado\n\nEste es el parrafo introductorio con **una fecha clave**.\n\n• Fecha: **15 de marzo**\n• Lugar: sede central\n\nGracias por su atencion."
    canvas = Image.new("RGB", (1200, 900), "white")
    draw = ImageDraw.Draw(canvas)
    box = BoxGeometry(x=20, y=20, w=1100, h=800)
    style = TextBoxStyle(max_font_size=60, min_font_size=20)
    result = render_text_box(draw, text, box, style, font_manager)
    assert not result.overflowed
    assert result.lines_rendered > 0


def test_fit_single_line_font_size_shrinks_long_name(font_manager):
    long_name = "Maria Fernanda de los Angeles Rodriguez Hernandez"
    size = fit_single_line_font_size(long_name, font_manager, "bold", max_width_px=300, max_size=48, min_size=18)
    short_name_size = fit_single_line_font_size("Ana", font_manager, "bold", max_width_px=300, max_size=48, min_size=18)
    assert size <= short_name_size
    assert 18 <= size <= 48
