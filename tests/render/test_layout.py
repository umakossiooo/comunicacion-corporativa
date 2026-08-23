from gran_auto.render.layout import LineBox, WordToken, measure_block_height, tokenize_blocks, wrap_tokens
from gran_auto.render.textmodel import parse_rich_text


def test_wrap_never_splits_a_word(font_manager):
    text = "Este es un parrafo con varias palabras que debe envolverse en varias lineas de texto"
    tokens = tokenize_blocks(parse_rich_text(text))
    lines = wrap_tokens(tokens, font_manager, "regular", 32, max_width_px=200)

    original_words = text.split()
    rendered_words = [t.text for line in lines for t in line.tokens]
    assert rendered_words == original_words
    assert len(lines) > 1


def test_wrap_respects_max_width(font_manager):
    text = "palabra " * 30
    tokens = tokenize_blocks(parse_rich_text(text.strip()))
    max_width = 300
    lines = wrap_tokens(tokens, font_manager, "regular", 28, max_width_px=max_width)

    for line in lines:
        width = 0.0
        space = font_manager.get("regular", 28).getlength(" ")
        for i, token in enumerate(line.tokens):
            width += font_manager.get("regular", 28).getlength(token.text)
            if i < len(line.tokens) - 1:
                width += space
        assert width <= max_width


def test_new_block_forces_line_break(font_manager):
    tokens = tokenize_blocks(parse_rich_text("Uno\n\nDos"))
    lines = wrap_tokens(tokens, font_manager, "regular", 24, max_width_px=1000)
    assert len(lines) == 2
    assert lines[0].block_id != lines[1].block_id


def test_bullet_lines_reserve_indent_on_every_wrapped_line(font_manager):
    long_bullet = "• " + ("palabra " * 20).strip()
    tokens = tokenize_blocks(parse_rich_text(long_bullet))
    lines = wrap_tokens(tokens, font_manager, "regular", 28, max_width_px=250, bullet_indent_px=50)
    assert len(lines) > 1
    assert all(line.is_bullet_line for line in lines)
    assert lines[0].is_first_line_of_block is True
    assert all(not line.is_first_line_of_block for line in lines[1:])


def _line(text: str, block_id: int) -> LineBox:
    token = WordToken(text=text, bold=False, block_kind="paragraph", block_id=block_id)
    return LineBox(tokens=[token], is_bullet_line=False, is_first_line_of_block=True, block_id=block_id)


def test_measure_block_height_adds_paragraph_spacing_between_blocks(font_manager):
    same_block = [_line("Uno", block_id=0), _line("Dos", block_id=0)]
    two_blocks = [_line("Uno", block_id=0), _line("Dos", block_id=1)]

    height_same_block = measure_block_height(same_block, font_manager, "regular", 24, 1.0, paragraph_spacing_px=18)
    height_two_blocks = measure_block_height(two_blocks, font_manager, "regular", 24, 1.0, paragraph_spacing_px=18)

    assert height_two_blocks == height_same_block + 18
