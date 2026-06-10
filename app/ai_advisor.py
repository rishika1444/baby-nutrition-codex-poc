import json
import os
from typing import Any

from app.models import NutritionPlanRequest, NutritionPlanResponse


DEFAULT_MODEL = "gpt-5.2"


def enrich_plan_with_ai(
    request: NutritionPlanRequest,
    plan: NutritionPlanResponse,
    *,
    enabled: bool = True,
) -> NutritionPlanResponse:
    if not enabled:
        plan.ai_enabled = False
        plan.ai_status = "AI layer not requested."
        return plan

    if not os.getenv("OPENAI_API_KEY"):
        plan.ai_enabled = False
        plan.ai_status = "Set OPENAI_API_KEY to enable AI personalization."
        return plan

    try:
        insights = _generate_ai_insights(request, plan)
    except Exception as exc:
        plan.ai_enabled = False
        plan.ai_status = f"AI layer unavailable: {exc}"
        return plan

    plan.ai_insights = insights
    plan.ai_enabled = True
    plan.ai_status = "AI personalization generated."
    return plan


def _generate_ai_insights(request: NutritionPlanRequest, plan: NutritionPlanResponse) -> list[str]:
    from openai import OpenAI

    client = OpenAI()
    model = os.getenv("OPENAI_MODEL", DEFAULT_MODEL)

    response = client.responses.create(
        model=model,
        instructions=(
            "You are a pediatric nutrition planning assistant. Provide cautious, practical, "
            "age-appropriate guidance for babies 6-12 months old. Do not diagnose medical "
            "conditions. Do not replace pediatrician advice. Respect allergies and diet preference."
        ),
        input=_build_prompt(request, plan),
    )

    return _parse_insights(response.output_text)


def _build_prompt(request: NutritionPlanRequest, plan: NutritionPlanResponse) -> str:
    payload: dict[str, Any] = {
        "baby_profile": request.model_dump(),
        "rule_based_plan": plan.model_dump(exclude={"ai_insights", "ai_enabled", "ai_status"}),
    }
    return (
        "Review this rule-based baby nutrition plan and return JSON only in this shape: "
        '{"insights":["short personalized insight", "..."]}. '
        "Include 3-5 concise insights about meal variety, safety, allergy caution, and next-food readiness. "
        f"Input: {json.dumps(payload)}"
    )


def _parse_insights(output_text: str) -> list[str]:
    parsed = json.loads(output_text)
    insights = parsed.get("insights", [])
    if not isinstance(insights, list):
        raise ValueError("AI response did not include an insights list")

    cleaned = [str(item).strip() for item in insights if str(item).strip()]
    if not cleaned:
        raise ValueError("AI response returned no usable insights")
    return cleaned[:5]
