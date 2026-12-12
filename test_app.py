import pytest

import app as app_module
import planner


@pytest.fixture
def client():
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


QUERY = "/results?stage=undergrad&field=cs&region=india&goals=funding&goals=mentorship"


def test_home_page_loads(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"Find my matches" in r.data


def test_results_page_shows_matches_reasons_and_plan(client):
    r = client.get(QUERY)
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Why it matched" in html
    assert "Your four-week plan" in html
    assert "Week 1" in html


def test_missing_answers_redirect_home_with_message(client):
    r = client.get("/results?field=cs", follow_redirects=True)
    assert b"Please choose your stage" in r.data


def test_api_returns_json_and_validates(client):
    ok = client.get("/api/matches?stage=school&field=science&region=india")
    assert ok.status_code == 200 and ok.get_json()
    assert client.get("/api/matches?stage=zzz").status_code == 400


def test_ai_button_hidden_without_key(client, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert b"Personalise with AI" not in client.get(QUERY).data


def test_ai_failure_falls_back_to_template(client, monkeypatch):
    monkeypatch.setattr(planner, "ai_available", lambda: True)
    monkeypatch.setattr(planner, "ai_plan", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    html = client.get(QUERY + "&ai=1").get_data(as_text=True)
    assert "could not be generated" in html
    assert "Week 1" in html
