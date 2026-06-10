from typing import Literal

from pydantic import BaseModel, Field, field_validator


FeedingType = Literal["breastfeeding", "formula", "mixed"]
DietPreference = Literal["vegetarian", "non_vegetarian"]


class NutritionPlanRequest(BaseModel):
    age_months: int = Field(..., ge=6, le=12)
    weight_kg: float = Field(..., gt=0)
    feeding_type: FeedingType
    diet_preference: DietPreference
    allergies: list[str] = Field(default_factory=list)

    @field_validator("allergies", mode="before")
    @classmethod
    def normalize_allergies(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [item.strip().lower() for item in value.split(",") if item.strip()]
        if isinstance(value, list):
            return [str(item).strip().lower() for item in value if str(item).strip()]
        raise TypeError("allergies must be a list or comma-separated string")


class DailyDietItem(BaseModel):
    meal_time: str
    food: str
    portion: str
    notes: str


class WeeklyMealDay(BaseModel):
    day: str
    breakfast: str
    lunch: str
    snack: str
    dinner: str


class NutritionPlanResponse(BaseModel):
    daily_diet_chart: list[DailyDietItem]
    weekly_meal_plan: list[WeeklyMealDay]
    nutrition_recommendations: list[str]
    foods_to_introduce_next: list[str]
    ai_insights: list[str] = Field(default_factory=list)
    ai_enabled: bool = False
    ai_status: str = "AI layer not requested."
