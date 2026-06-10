from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_check() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_plan_returns_required_outputs() -> None:
    response = client.post(
        "/plans",
        json={
            "age_months": 8,
            "weight_kg": 8.1,
            "feeding_type": "mixed",
            "diet_preference": "vegetarian",
            "allergies": ["egg"],
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["daily_diet_chart"]) == 4
    assert len(payload["weekly_meal_plan"]) == 7
    assert payload["nutrition_recommendations"]
    assert "Egg yolk mash" not in str(payload)


def test_create_plan_ai_falls_back_without_api_key(monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    response = client.post(
        "/plans?use_ai=true",
        json={
            "age_months": 8,
            "weight_kg": 8.1,
            "feeding_type": "mixed",
            "diet_preference": "vegetarian",
            "allergies": [],
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["ai_enabled"] is False
    assert payload["ai_insights"] == []
    assert payload["ai_status"] == "Set OPENAI_API_KEY to enable AI personalization."
    assert len(payload["weekly_meal_plan"]) == 7


def test_age_validation() -> None:
    response = client.post(
        "/plans",
        json={
            "age_months": 5,
            "weight_kg": 7.0,
            "feeding_type": "formula",
            "diet_preference": "vegetarian",
            "allergies": [],
        },
    )

    assert response.status_code == 422
