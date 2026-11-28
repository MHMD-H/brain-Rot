"""Offline interaction smoke checks; no database or model data required."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


APP = str(Path(__file__).with_name("app.py"))


def test_all_pages_share_mart_and_report_handles_unsupported_question():
    at = AppTest.from_file(APP).run()
    assert not at.exception
    assert "Mart Overview" in at.title[0].value
    assert "Results not available yet" in " ".join(x.value for x in at.info)

    at.selectbox[0].set_value("ukhls").run()
    assert not at.exception
    assert "UKHLS" in at.markdown[1].value or "UKHLS" in " ".join(x.value for x in at.markdown)
    at.radio[0].set_value("Cluster Explorer").run()
    assert not at.exception
    assert "Results not available yet" in " ".join(x.value for x in at.info)

    at.radio[0].set_value("Ask the Analysis").run()
    assert not at.exception
    at.button[0].click().run()
    assert not at.exception
    assert at.text_area[0].value == "What does the loneliness score mean?"
    at.button[3].click().run()
    assert not at.exception
    assert "Report preview" in " ".join(x.value for x in at.subheader)
    at.text_area[0].set_value("Can we show a trend over time?").run()
    at.button[3].click().run()
    assert "Only Wave 15" in " ".join(x.value for x in at.markdown)
