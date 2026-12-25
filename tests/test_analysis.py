import pandas as pd
import pytest

from commerceiq.analysis import load_analyses, to_markdown


def test_every_analysis_states_its_question():
    analyses = load_analyses()
    assert len(analyses) == 48
    assert all(item.question.endswith((".", "?", ")")) for item in analyses)
    assert len({item.name[:2] for item in analyses}) == len(analyses)


def test_missing_header_is_reported(tmp_path):
    (tmp_path / "01_x.sql").write_text("-- question: Why?\nSELECT 1", encoding="utf-8")
    with pytest.raises(ValueError, match="concepts"):
        load_analyses(tmp_path)


def test_markdown_table_marks_truncated_results():
    table = to_markdown(pd.DataFrame({"a": range(20), "b": [None] * 20}), limit=3)
    assert table.splitlines()[0] == "| a | b |"
    assert "First 3 of 20 rows" in table
