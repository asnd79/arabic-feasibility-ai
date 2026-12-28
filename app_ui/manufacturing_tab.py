"""Renderer for the "manufacturing" tab."""
import streamlit as st
from core.manufacturing_model import calculate_manufacturing_economics


def render_manufacturing_tab(ctx):
    currency = ctx.currency
    fmt_money = ctx.fmt_money
    is_ar = ctx.is_ar

    st.subheader("نموذج اقتصاديات التصنيع والطاقة الإنتاجية" if is_ar else "Manufacturing economics and capacity model")
    st.caption(
        "احسب أثر استغلال الطاقة الإنتاجية وهيكل التكلفة على الربحية ونقطة التعادل."
        if is_ar else
        "Estimate how capacity utilization and unit economics affect operating profit and break-even."
    )
    mfg_left, mfg_right = st.columns(2)
    with mfg_left:
        mfg_capacity = st.number_input(
            "الطاقة الإنتاجية السنوية (وحدة)" if is_ar else "Installed annual capacity (units)",
            min_value=1.0, value=10000.0, step=500.0, key="mfg_capacity",
        )
        mfg_utilization_pct = st.number_input(
            "نسبة استغلال الطاقة (%)" if is_ar else "Capacity utilization (%)",
            min_value=0.0, max_value=100.0, value=75.0, step=1.0, key="mfg_utilization",
        )
        mfg_fixed_costs = st.number_input(
            "التكاليف الثابتة السنوية" if is_ar else "Annual fixed costs",
            min_value=0.0, value=200000.0, step=5000.0, key="mfg_fixed_costs",
        )
    with mfg_right:
        mfg_price = st.number_input(
            "سعر بيع الوحدة" if is_ar else "Selling price per unit",
            min_value=0.0, value=100.0, step=5.0, key="mfg_price",
        )
        mfg_variable_cost = st.number_input(
            "التكلفة المتغيرة للوحدة" if is_ar else "Variable cost per unit",
            min_value=0.0, value=60.0, step=5.0, key="mfg_variable_cost",
        )
    try:
        mfg = calculate_manufacturing_economics(
            mfg_capacity, mfg_utilization_pct / 100,
            mfg_price, mfg_variable_cost, mfg_fixed_costs,
        )
        mfg_metrics = st.columns(3)
        mfg_metrics[0].metric(
            "الإنتاج السنوي" if is_ar else "Annual production",
            f"{mfg['annual_production_units']:,.0f}",
        )
        mfg_metrics[1].metric(
            "الإيرادات السنوية" if is_ar else "Annual revenue",
            fmt_money(mfg["annual_revenue"], currency),
        )
        mfg_metrics[2].metric(
            "الربح التشغيلي السنوي" if is_ar else "Annual operating profit",
            fmt_money(mfg["annual_operating_profit"], currency),
        )
        detail_left, detail_right = st.columns(2)
        with detail_left:
            st.metric(
                "وحدات التعادل" if is_ar else "Break-even units",
                f"{mfg['break_even_units']:,.0f}" if mfg["break_even_units"] is not None else "N/A",
            )
            st.metric(
                "استغلال الطاقة عند التعادل" if is_ar else "Break-even utilization",
                f"{mfg['break_even_utilization_rate']:.1%}" if mfg["break_even_utilization_rate"] is not None else "N/A",
            )
        with detail_right:
            st.metric(
                "هامش الأمان" if is_ar else "Margin of safety",
                f"{mfg['margin_of_safety_pct']:.1f}%" if mfg["margin_of_safety_pct"] is not None else "N/A",
            )
            st.metric(
                "الطاقة غير المستغلة" if is_ar else "Unused capacity",
                f"{mfg['unused_capacity_units']:,.0f}",
            )
        if mfg["break_even_units"] is None:
            st.warning(
                "هامش المساهمة للوحدة غير موجب؛ لا يمكن تغطية التكاليف الثابتة بهذه الأسعار والتكاليف."
                if is_ar else
                "Unit contribution is not positive; fixed costs cannot be covered at these prices and costs."
            )
        elif not mfg["break_even_within_installed_capacity"]:
            st.warning(
                "نقطة التعادل تتطلب استغلالاً يتجاوز 100% من الطاقة المركبة؛ يلزم رفع هامش المساهمة أو خفض التكاليف الثابتة أو زيادة الطاقة."
                if is_ar else
                "Break-even requires more than 100% of installed capacity; improve contribution margin, reduce fixed costs, or expand capacity."
            )
        st.caption(
            "النموذج تشغيلي أولي؛ لا يشمل الضرائب أو التمويل أو الإهلاك أو رأس المال العامل أو الإحلال الرأسمالي."
            if is_ar else
            "This is an operating model; taxes, financing, depreciation, working capital, and replacement capex are excluded."
        )
    except ValueError as exc:
        st.error(str(exc))
