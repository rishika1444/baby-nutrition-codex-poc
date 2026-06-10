from fastapi import FastAPI

from app.ai_advisor import enrich_plan_with_ai
from app.models import NutritionPlanRequest, NutritionPlanResponse
from app.planner import build_nutrition_plan

app = FastAPI(
    title="Baby Nutrition Planner",
    description="Starter API for 6-12 month baby nutrition planning.",
    version="0.1.0",
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/plans", response_model=NutritionPlanResponse)
def create_plan(request: NutritionPlanRequest, use_ai: bool = False) -> NutritionPlanResponse:
    plan = build_nutrition_plan(request)
    return enrich_plan_with_ai(request, plan, enabled=use_ai)
