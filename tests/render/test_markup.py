from gran_auto.render.markup import InlineRun, parse_inline_markup


def test_plain_text_single_run():
    assert parse_inline_markup("hola mundo") == [InlineRun("hola mundo", bold=False)]


def test_single_bold_span():
    result = parse_inline_markup("el evento es el **15 de marzo** en la sede central")
    assert result == [
        InlineRun("el evento es el ", bold=False),
        InlineRun("15 de marzo", bold=True),
        InlineRun(" en la sede central", bold=False),
    ]


def test_multiple_bold_spans():
    result = parse_inline_markup("**Hola** mundo **de nuevo**")
    assert result == [
        InlineRun("Hola", bold=True),
        InlineRun(" mundo ", bold=False),
        InlineRun("de nuevo", bold=True),
    ]


def test_bold_at_start_and_end_with_no_surrounding_text():
    result = parse_inline_markup("**todo en negritas**")
    assert result == [InlineRun("todo en negritas", bold=True)]


def test_unclosed_marker_is_treated_as_literal_text():
    result = parse_inline_markup("esto tiene un ** suelto sin cerrar")
    assert result == [InlineRun("esto tiene un ** suelto sin cerrar", bold=False)]


def test_empty_string_returns_empty_list():
    assert parse_inline_markup("") == []
