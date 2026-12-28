"""Renderer for the "agriculture" tab."""
import streamlit as st
from core.agriculture_model import calculate_agriculture_economics


def render_agriculture_tab(ctx):
    currency = ctx.currency
    fmt_money = ctx.fmt_money
    is_ar = ctx.is_ar

    st.subheader("نموذج الجدوى الزراعية" if is_ar else "Agriculture feasibility model")
    st.caption("أدخل بيانات المشروع الفعلية؛ القيم الافتراضية للتجربة فقط." if is_ar else "Enter project-specific inputs; defaults are illustrative only.")
    area = st.number_input("المساحة (هكتار)" if is_ar else "Area (hectares)", min_value=0.01, value=10.0, key="ag_area_ui")
    yield_rate = st.number_input("الإنتاجية (طن/هكتار/دورة)" if is_ar else "Yield (tonnes/hectare/cycle)", min_value=0.0, value=4.0, key="ag_yield_ui")
    cycles = st.number_input("الدورات سنوياً" if is_ar else "Cycles per year", min_value=1, max_value=12, value=1, key="ag_cycles_ui")
    price = st.number_input("سعر الطن" if is_ar else "Price per tonne", min_value=0.0, value=1000.0, key="ag_price_ui")
    variable_cost = st.number_input("إجمالي التكلفة المتغيرة للهكتار/الدورة" if is_ar else "Total variable cost per hectare/cycle", min_value=0.0, value=620.0, key="ag_var_ui")
    fixed_cost = st.number_input("التكاليف الثابتة السنوية" if is_ar else "Annual fixed costs", min_value=0.0, value=5000.0, key="ag_fixed_ui")
    try:
        ag = calculate_agriculture_economics(
            area, yield_rate, int(cycles), price,
            {"other": variable_cost}, fixed_cost,
        )
        cols = st.columns(3)
        cols[0].metric("الإنتاج السنوي" if is_ar else "Annual production", f"{ag['annual_production_tonnes']:,.2f}")
        cols[1].metric("الإيرادات" if is_ar else "Revenue", fmt_money(ag["annual_revenue"], currency))
        cols[2].metric("الربح التشغيلي" if is_ar else "Operating profit", fmt_money(ag["annual_operating_profit"], currency))
        st.write(("إنتاج التعادل: " if is_ar else "Break-even production: ") + (f"{ag['break_even_production_tonnes']:,.2f}" if ag["break_even_production_tonnes"] is not None else "N/A"))
        st.write(("سعر التعادل للطن: " if is_ar else "Break-even price per tonne: ") + (fmt_money(ag["break_even_selling_price_per_tonne"], currency) if ag["break_even_selling_price_per_tonne"] is not None else "N/A"))
    except ValueError as exc:
        st.error(str(exc))
    st.warning("النموذج لا يشمل الأرض والبنية التحتية والضرائب والتمويل ومخاطر المحصول؛ استبدل كل القيم الافتراضية ببيانات موثقة." if is_ar else "Land, infrastructure, taxes, financing and crop risks are excluded; replace all defaults with sourced data.")
