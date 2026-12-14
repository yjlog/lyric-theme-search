"""Smoke-test the three Streamlit views with a small real slice of the corpus."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import load_data
from fetch_data import DATA, FILES


@pytest.mark.skipif(not all((DATA / name).is_file() for name in FILES), reason="Run python fetch_data.py")
def test_search_inspect_compare_and_clear(monkeypatch):
    sample = load_data.load_catalog(limit=5000)
    monkeypatch.setattr(load_data, "load_catalog", lambda: sample)
    path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(path), default_timeout=30).run()
    app.text_input[0].set_value("night train").run()
    assert not app.exception
    assert [tab.label for tab in app.tabs] == ["Search results", "Track details", "Compare genres"]
    ranked, parts, rates = (table.value for table in app.dataframe)
    assert len(ranked) == 10
    assert parts["Contribution"].sum() == pytest.approx(ranked["Score"].iloc[0])
    assert rates["Tracks in genre"].sum() == 1856
    app.selectbox[0].select("Rock").run()
    assert set(app.dataframe[0].value["Genre"]) == {"Rock"}
    app.text_input[0].set_value("zzzxxyy").run()
    assert not app.exception and app.info and not app.dataframe
