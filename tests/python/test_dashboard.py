"""Needs Postgres with the marts built. MARTS_SCHEMA selects the schema."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).parents[2] / "app" / "dashboard.py"


def test_dashboard_renders_and_filters_by_year():
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert not app.exception
    all_years = app.metric[0].value

    app.selectbox[0].set_value(app.selectbox[0].options[-1]).run()
    assert not app.exception
    assert app.metric[0].value != all_years
