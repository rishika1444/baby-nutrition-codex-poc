import html

import pandas as pd
import streamlit as st
from pydantic import ValidationError

from app.ai_advisor import enrich_plan_with_ai
from app.models import NutritionPlanRequest, NutritionPlanResponse
from app.planner import build_nutrition_plan


st.set_page_config(
    page_title="Baby Nutrition Planner",
    page_icon="B",
    layout="wide",
)


def main() -> None:
    _apply_theme()
    _render_header()

    with st.sidebar:
        st.header("Plan inputs")
        age_months = st.slider("Age in months", min_value=6, max_value=12, value=8, help="Supported range: 6-12 months.")
        weight_kg = st.number_input(
            "Weight in kg",
            min_value=0.1,
            max_value=20.0,
            value=8.0,
            step=0.1,
        )
        feeding_type = st.selectbox(
            "Feeding type",
            options=["breastfeeding", "formula", "mixed"],
            index=2,
            format_func=_format_option,
        )
        diet_preference = st.radio(
            "Diet preference",
            options=["vegetarian", "non_vegetarian"],
            format_func=_format_option,
            horizontal=True,
        )
        allergies_text = st.text_input("Known allergies", placeholder="egg, dairy, fish")
        use_ai = st.checkbox("Use AI personalization", value=False)
        st.button("Refresh plan", type="primary", use_container_width=True)

    try:
        request = NutritionPlanRequest(
            age_months=age_months,
            weight_kg=weight_kg,
            feeding_type=feeding_type,
            diet_preference=diet_preference,
            allergies=allergies_text,
        )
    except ValidationError as exc:
        st.error("Please check the entered details.")
        st.json(exc.errors())
        return

    plan = enrich_plan_with_ai(request, build_nutrition_plan(request), enabled=use_ai)
    _render_summary(request, plan)
    _render_plan(plan)


def _render_header() -> None:
    st.markdown(
        """
        <section class="hero">
            <div>
                <p class="eyebrow">AI Powered Baby Nutrition Planner</p>
                <h1>Build a gentle meal plan for 6-12 month babies</h1>
                <p class="hero-copy">
                    Balanced daily meals, weekly variety, allergy-aware food choices,
                    and optional AI personalization in one simple workspace.
                </p>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )


def _render_summary(request: NutritionPlanRequest, plan: NutritionPlanResponse) -> None:
    allergy_label = ", ".join(request.allergies) if request.allergies else "None listed"
    ai_label = "On" if plan.ai_enabled else "Off"
    metric_cards = [
        ("Age", f"{request.age_months} months", "Planner supports 6-12 months"),
        ("Weight", f"{request.weight_kg:.1f} kg", "Used for guidance notes"),
        ("Diet", _format_option(request.diet_preference), f"Allergies: {allergy_label}"),
        ("AI", ai_label, plan.ai_status),
    ]

    columns = st.columns(4)
    for column, (label, value, detail) in zip(columns, metric_cards):
        with column:
            st.markdown(
                f"""
                <div class="metric-card">
                    <span>{html.escape(label)}</span>
                    <strong>{html.escape(value)}</strong>
                    <p>{html.escape(detail)}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _render_plan(plan: NutritionPlanResponse) -> None:
    daily_diet_chart = _daily_chart_dataframe(plan)
    weekly_meal_plan = _weekly_plan_dataframe(plan)

    st.markdown(
        """
        <div class="workspace-title">
            <span>Meal plan workspace</span>
            <p>Switch between the daily chart, weekly rhythm, practical guidance, and optional AI notes.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    daily_tab, weekly_tab, guidance_tab, ai_tab = st.tabs(
        ["Daily chart", "Weekly plan", "Recommendations", "AI insights"]
    )

    with daily_tab:
        st.markdown('<div class="section-heading">Today at a glance</div>', unsafe_allow_html=True)
        st.dataframe(daily_diet_chart, hide_index=True, use_container_width=True)

    with weekly_tab:
        st.markdown('<div class="section-heading">Seven day rotation</div>', unsafe_allow_html=True)
        st.dataframe(weekly_meal_plan, hide_index=True, use_container_width=True)

    with guidance_tab:
        recommendations_col, next_foods_col = st.columns(2)

        with recommendations_col:
            _render_list_card("Nutrition recommendations", plan.nutrition_recommendations)

        with next_foods_col:
            next_foods = plan.foods_to_introduce_next or ["No new foods are queued for the next age window."]
            _render_list_card("Foods to introduce next", next_foods)

        st.info("This planner is for PoC support only. Review baby feeding decisions with a pediatrician.")

    with ai_tab:
        st.markdown(f'<div class="ai-status">{html.escape(plan.ai_status)}</div>', unsafe_allow_html=True)
        if plan.ai_insights:
            _render_list_card("Personalized AI notes", plan.ai_insights)
        else:
            st.write("AI insights will appear here when AI personalization is enabled and quota is available.")


def _daily_chart_dataframe(plan: NutritionPlanResponse) -> pd.DataFrame:
    return pd.DataFrame([item.model_dump() for item in plan.daily_diet_chart]).rename(
        columns={
            "meal_time": "Meal time",
            "food": "Food",
            "portion": "Portion",
            "notes": "Notes",
        }
    )


def _weekly_plan_dataframe(plan: NutritionPlanResponse) -> pd.DataFrame:
    return pd.DataFrame([day.model_dump() for day in plan.weekly_meal_plan]).rename(
        columns={
            "day": "Day",
            "breakfast": "Breakfast",
            "lunch": "Lunch",
            "snack": "Snack",
            "dinner": "Dinner",
        }
    )


def _render_list_card(title: str, items: list[str]) -> None:
    rows = "".join(f"<li>{html.escape(item)}</li>" for item in items)
    st.markdown(
        f"""
        <div class="list-card">
            <h3>{html.escape(title)}</h3>
            <ul>{rows}</ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _apply_theme() -> None:
    st.markdown(
        """
        <style>
            :root {
                --ink: #24302f;
                --muted: #60706c;
                --mint: #dff2e6;
                --sage: #6f9b7c;
                --coral: #d96f5f;
                --gold: #f3c969;
                --paper: #fffaf2;
                --line: #e8dfcf;
            }

            .stApp {
                background:
                    radial-gradient(circle at top left, rgba(243, 201, 105, 0.25), transparent 28rem),
                    linear-gradient(135deg, #fffaf2 0%, #f7fbf6 50%, #eef7f9 100%);
                color: var(--ink);
            }

            .block-container {
                max-width: 1180px;
                padding-top: 2rem;
                padding-bottom: 3rem;
            }

            .hero {
                border: 1px solid rgba(111, 155, 124, 0.28);
                border-radius: 8px;
                padding: 2rem;
                margin-bottom: 1.2rem;
                background:
                    linear-gradient(135deg, rgba(255, 250, 242, 0.96), rgba(223, 242, 230, 0.9)),
                    linear-gradient(90deg, rgba(217, 111, 95, 0.1), rgba(111, 155, 124, 0.14));
                box-shadow: 0 14px 34px rgba(36, 48, 47, 0.08);
            }

            .eyebrow {
                color: var(--coral);
                font-size: 0.78rem;
                font-weight: 800;
                letter-spacing: 0;
                margin: 0 0 0.4rem;
                text-transform: uppercase;
            }

            .hero h1 {
                color: var(--ink);
                font-size: clamp(2rem, 4vw, 3.4rem);
                line-height: 1.05;
                letter-spacing: 0;
                margin: 0;
                max-width: 760px;
            }

            .hero-copy {
                color: var(--muted);
                font-size: 1.06rem;
                line-height: 1.6;
                margin: 1rem 0 0;
                max-width: 740px;
            }

            .metric-card,
            .list-card {
                border: 1px solid var(--line);
                border-radius: 8px;
                background: rgba(255, 255, 255, 0.9);
                box-shadow: 0 10px 24px rgba(36, 48, 47, 0.06);
            }

            .metric-card {
                min-height: 132px;
                padding: 1rem;
                position: relative;
                overflow: hidden;
            }

            .metric-card::before {
                background: linear-gradient(180deg, var(--sage), var(--gold));
                content: "";
                height: 100%;
                left: 0;
                position: absolute;
                top: 0;
                width: 5px;
            }

            .metric-card span {
                color: var(--muted);
                display: block;
                font-size: 0.8rem;
                font-weight: 700;
                margin-bottom: 0.45rem;
                text-transform: uppercase;
            }

            .metric-card strong {
                color: var(--ink);
                display: block;
                font-size: 1.45rem;
                line-height: 1.2;
                margin-bottom: 0.5rem;
            }

            .metric-card p {
                color: var(--muted);
                font-size: 0.9rem;
                line-height: 1.35;
                margin: 0;
            }

            .section-heading {
                color: var(--ink);
                font-size: 1.15rem;
                font-weight: 800;
                margin: 0.4rem 0 0.8rem;
            }

            .workspace-title {
                border: 1px solid rgba(111, 155, 124, 0.26);
                border-radius: 8px;
                background: rgba(255, 255, 255, 0.74);
                margin: 1.25rem 0 0.75rem;
                padding: 1rem 1.15rem;
            }

            .workspace-title span {
                color: var(--ink);
                display: block;
                font-size: 1.2rem;
                font-weight: 800;
                line-height: 1.2;
            }

            .workspace-title p {
                color: var(--muted);
                margin: 0.35rem 0 0;
            }

            .list-card {
                min-height: 260px;
                padding: 1.15rem 1.25rem;
            }

            .list-card h3 {
                color: var(--ink);
                font-size: 1.1rem;
                margin: 0 0 0.8rem;
            }

            .list-card ul {
                color: var(--muted);
                line-height: 1.55;
                margin-bottom: 0;
                padding-left: 1.2rem;
            }

            .list-card li {
                margin-bottom: 0.6rem;
            }

            .ai-status {
                border-left: 4px solid var(--sage);
                color: var(--muted);
                margin: 0.6rem 0 1rem;
                padding: 0.35rem 0 0.35rem 0.8rem;
            }

            div[data-testid="stSidebar"] {
                background: #f8f3ea;
                border-right: 1px solid var(--line);
            }

            div[data-testid="stDataFrame"] {
                border: 1px solid var(--line);
                border-radius: 8px;
                overflow: hidden;
                box-shadow: 0 10px 22px rgba(36, 48, 47, 0.05);
            }

            .stTabs [data-baseweb="tab-list"] {
                background: rgba(255, 255, 255, 0.7);
                border: 1px solid var(--line);
                border-radius: 8px;
                gap: 0.35rem;
                padding: 0.35rem;
            }

            .stTabs [data-baseweb="tab"] {
                background: rgba(255, 255, 255, 0.86);
                border: 1px solid rgba(111, 155, 124, 0.22);
                border-radius: 8px;
                color: var(--ink) !important;
                font-weight: 800;
                padding-left: 1rem;
                padding-right: 1rem;
            }

            .stTabs [data-baseweb="tab"] p,
            .stTabs [data-baseweb="tab"] span,
            .stTabs [data-baseweb="tab"] div {
                color: var(--ink) !important;
                font-weight: 800;
            }

            .stTabs [data-baseweb="tab"]:hover {
                background: var(--mint);
                border-color: var(--sage);
                color: var(--ink) !important;
            }

            .stTabs [aria-selected="true"] {
                background: var(--sage) !important;
                border-color: var(--sage) !important;
                color: #ffffff !important;
            }

            .stTabs [aria-selected="true"] p,
            .stTabs [aria-selected="true"] span,
            .stTabs [aria-selected="true"] div {
                color: #ffffff !important;
            }

            .stButton > button {
                background: var(--sage);
                border: 1px solid var(--sage);
                border-radius: 8px;
                box-shadow: 0 8px 18px rgba(111, 155, 124, 0.2);
                color: #ffffff;
                font-weight: 800;
            }

            .stButton > button:hover {
                background: #5f8d70;
                border-color: #5f8d70;
                color: #ffffff;
            }

            .stAlert {
                border-radius: 8px;
            }

            @media (max-width: 780px) {
                .hero {
                    padding: 1.3rem;
                }

                .metric-card {
                    min-height: auto;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _format_option(value: str) -> str:
    return value.replace("_", " ").title()


if __name__ == "__main__":
    main()
