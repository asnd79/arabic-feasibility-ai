"""Renderer for the "sensitivity" tab."""
import streamlit as st
from core.sensitivity import calculate_sensitivity


def render_sensitivity_tab(ctx):
    initial_investment = ctx.initial_investment
    is_ar = ctx.is_ar
    monthly_costs = ctx.monthly_costs
    monthly_revenue = ctx.monthly_revenue

    st.subheader("مصفوفة حساسية الربح الشهري" if is_ar else "Monthly profit sensitivity matrix")
    sensitivity = calculate_sensitivity(initial_investment, monthly_revenue, monthly_costs)
    cost_labels = [f"{change:+.0%}" for change in sensitivity["cost_changes"]]
    sensitivity_rows = []
    for scenario in sensitivity["scenarios"]:
        row = {("تغير الإيرادات" if is_ar else "Revenue change"): f"{scenario['revenue_change']:+.0%}"}
        for label, result in zip(cost_labels, scenario["results"]):
            row[f"{'تغير التكلفة' if is_ar else 'Cost change'} {label}"] = round(result["monthly_profit"], 2)
        sensitivity_rows.append(row)
    st.dataframe(sensitivity_rows, use_container_width=True, hide_index=True)
    st.caption(
        "القيم تمثل الربح الشهري عند تغير الإيرادات والتكاليف بالنسبة المئوية."
        if is_ar else
        "Values show monthly profit under percentage changes in revenue and costs."
    )
