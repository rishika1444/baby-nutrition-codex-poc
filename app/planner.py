import pandas as pd

from app.data_loader import load_foods, load_meal_templates
from app.models import DailyDietItem, NutritionPlanRequest, NutritionPlanResponse, WeeklyMealDay


DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def build_nutrition_plan(request: NutritionPlanRequest) -> NutritionPlanResponse:
    foods = _filter_foods(load_foods(), request)
    templates = load_meal_templates()

    return NutritionPlanResponse(
        daily_diet_chart=_build_daily_diet_chart(templates, foods),
        weekly_meal_plan=_build_weekly_meal_plan(foods),
        nutrition_recommendations=_build_recommendations(request),
        foods_to_introduce_next=_foods_to_introduce_next(foods, request.age_months),
    )


def _filter_foods(foods: pd.DataFrame, request: NutritionPlanRequest) -> pd.DataFrame:
    filtered = foods[foods["min_age_months"] <= request.age_months].copy()

    if request.diet_preference == "vegetarian":
        filtered = filtered[filtered["diet_type"].isin(["vegetarian", "both"])]

    allergies = {allergy.lower() for allergy in request.allergies}
    if allergies:
        filtered = filtered[
            ~filtered["allergens"].fillna("").str.lower().apply(
                lambda allergens: any(allergy in allergens for allergy in allergies)
            )
        ]

    if filtered.empty:
        return foods[foods["min_age_months"] <= request.age_months].copy()
    return filtered.reset_index(drop=True)


def _build_daily_diet_chart(templates: pd.DataFrame, foods: pd.DataFrame) -> list[DailyDietItem]:
    meals: list[DailyDietItem] = []
    for index, template in templates.iterrows():
        category_foods = foods[foods["category"] == template["category"]]
        selected = category_foods.iloc[0] if not category_foods.empty else foods.iloc[index % len(foods)]
        meals.append(
            DailyDietItem(
                meal_time=template["meal_time"],
                food=selected["food_name"],
                portion=template["portion"],
                notes=selected["notes"],
            )
        )
    return meals


def _build_weekly_meal_plan(foods: pd.DataFrame) -> list[WeeklyMealDay]:
    breakfast_foods = _foods_by_category(foods, "grain")
    lunch_foods = _foods_by_category(foods, "protein")
    snack_foods = _foods_by_category(foods, "fruit")
    dinner_foods = _foods_by_category(foods, "vegetable")

    plan: list[WeeklyMealDay] = []
    for index, day in enumerate(DAYS):
        plan.append(
            WeeklyMealDay(
                day=day,
                breakfast=breakfast_foods[index % len(breakfast_foods)],
                lunch=lunch_foods[index % len(lunch_foods)],
                snack=snack_foods[index % len(snack_foods)],
                dinner=dinner_foods[index % len(dinner_foods)],
            )
        )
    return plan


def _foods_to_introduce_next(foods: pd.DataFrame, age_months: int) -> list[str]:
    next_foods = foods[foods["min_age_months"].between(age_months + 1, age_months + 2)]
    return next_foods["food_name"].drop_duplicates().head(5).tolist()


def _build_recommendations(request: NutritionPlanRequest) -> list[str]:
    recommendations = [
        "Offer soft, mashed, or finely chopped foods appropriate for developmental readiness.",
        "Introduce one new food at a time and watch for reactions over the next 2-3 days.",
        "Continue breast milk or formula as the primary nutrition source through 12 months.",
    ]

    if request.weight_kg < 7:
        recommendations.append("Discuss growth and calorie needs with a pediatrician if weight gain is a concern.")
    if request.feeding_type == "breastfeeding":
        recommendations.append("Ask the pediatrician whether vitamin D or iron supplementation is needed.")
    if request.allergies:
        recommendations.append("Avoid known allergens and review substitutions with a pediatrician or dietitian.")

    return recommendations


def _foods_by_category(foods: pd.DataFrame, category: str) -> list[str]:
    names = foods.loc[foods["category"] == category, "food_name"].drop_duplicates().tolist()
    if names:
        return names
    return foods["food_name"].drop_duplicates().tolist()
