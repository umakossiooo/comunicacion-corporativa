from gran_auto.render.textmodel import parse_rich_text


def test_single_paragraph():
    blocks = parse_rich_text("Este es un parrafo simple.")
    assert len(blocks) == 1
    assert blocks[0].kind == "paragraph"


def test_paragraph_lines_are_joined_with_space():
    blocks = parse_rich_text("Primera linea\nsegunda linea del mismo parrafo")
    assert len(blocks) == 1
    joined = "".join(run.text for run in blocks[0].runs)
    assert joined == "Primera linea segunda linea del mismo parrafo"


def test_blank_line_separates_paragraphs():
    blocks = parse_rich_text("Parrafo uno.\n\nParrafo dos.")
    assert [b.kind for b in blocks] == ["paragraph", "paragraph"]


def test_bullet_lines_become_individual_blocks():
    raw = "Detalles:\n\n• Fecha: 15 de marzo\n• Lugar: sede central\n\nGracias."
    blocks = parse_rich_text(raw)
    assert [b.kind for b in blocks] == ["paragraph", "bullet", "bullet", "paragraph"]
    assert "".join(r.text for r in blocks[1].runs) == "Fecha: 15 de marzo"
    assert "".join(r.text for r in blocks[2].runs) == "Lugar: sede central"


def test_bullet_preserves_inline_bold():
    blocks = parse_rich_text("• Fecha: **15 de marzo**")
    assert len(blocks) == 1
    assert blocks[0].kind == "bullet"
    assert any(run.bold for run in blocks[0].runs)


def test_empty_text_returns_no_blocks():
    assert parse_rich_text("") == []
    assert parse_rich_text("   \n\n   ") == []
