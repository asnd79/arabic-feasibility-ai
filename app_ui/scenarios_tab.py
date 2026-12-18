"""Renderer for the "scenarios" tab."""
import streamlit as st
from core.scenarios import compare_scenarios


def render_scenarios_tab(ctx):
    initial_investment = ctx.initial_investment
    is_ar = ctx.is_ar
    monthly_costs = ctx.monthly_costs
    monthly_revenue = ctx.monthly_revenue

    st.subheader("مقارنة السيناريوهات" if is_ar else "Scenario comparison")
    scenarios = compare_scenarios(initial_investment, monthly_revenue, monthly_costs)
    scenario_names = {
        "optimistic": "متفائل" if is_ar else "Optimistic",
        "base": "أساسي" if is_ar else "Base",
        "pessimistic": "متحفظ" if is_ar else "Pessimistic",
    }
    scenario_rows = []
    for key, value in scenarios.items():
        scenario_rows.append({
            ("السيناريو" if is_ar else "Scenario"): scenario_names[key],
            ("الإيرادات الشهرية" if is_ar else "Monthly revenue"): round(value["monthly_revenue"], 2),
            ("التكاليف الشهرية" if is_ar else "Monthly costs"): round(value["monthly_costs"], 2),
            ("الربح الشهري" if is_ar else "Monthly profit"): round(value["monthly_profit"], 2),
            ("العائد السنوي ROI %" if is_ar else "Annual ROI %"): round(value["roi"], 2) if value["roi"] is not None else None,
        })
    st.dataframe(scenario_rows, use_container_width=True, hide_index=True)
