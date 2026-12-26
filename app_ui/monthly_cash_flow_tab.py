"""Renderer for the "monthly cash flow" tab."""
import streamlit as st
from core.financial_engine import calculate_npv
from core.monthly_cash_flow import build_monthly_project_cash_flows, parse_monthly_series


def render_monthly_cash_flow_tab(ctx):
    currency = ctx.currency
    discount_rate = ctx.discount_rate
    fmt_money = ctx.fmt_money
    initial_investment = ctx.initial_investment
    is_ar = ctx.is_ar
    monthly_costs = ctx.monthly_costs
    monthly_revenue = ctx.monthly_revenue

    st.subheader("التدفقات النقدية الشهرية" if is_ar else "Monthly cash flow")
    st.caption("نموذج شهري تشغيلي؛ التمويل والضرائب والإهلاك غير مشمولة." if is_ar else "Monthly operating model; financing, taxes and depreciation are excluded.")
    months = st.number_input("عدد الأشهر" if is_ar else "Months", min_value=1, max_value=60, value=12, key="mcf_months")
    mcf_schedule_mode = st.selectbox(
        "طريقة إدخال التدفقات" if is_ar else "Cash-flow input mode",
        options=[0, 1],
        format_func=lambda mode: (
            ("قيمة شهرية ثابتة" if is_ar else "Flat monthly values")
            if mode == 0 else
            ("جدول شهري مخصص" if is_ar else "Custom monthly schedule")
        ),
        key="mcf_schedule_mode",
    )
    schedule_error = None
    if mcf_schedule_mode == 0:
        m_revenue = st.number_input("الإيراد الشهري" if is_ar else "Monthly revenue", min_value=0.0, value=float(monthly_revenue), key="mcf_revenue")
        m_costs = st.number_input("التكاليف الشهرية" if is_ar else "Monthly costs", min_value=0.0, value=float(monthly_costs), key="mcf_costs")
        monthly_revenues = [m_revenue] * int(months)
        monthly_costs = [m_costs] * int(months)
    else:
        default_revenue_schedule = ", ".join([str(float(monthly_revenue))] * int(months))
        default_cost_schedule = ", ".join([str(float(monthly_costs))] * int(months))
        schedule_col1, schedule_col2 = st.columns(2)
        with schedule_col1:
            revenue_schedule_text = st.text_area(
                "الإيرادات لكل شهر" if is_ar else "Revenue for each month",
                value=default_revenue_schedule,
                key="mcf_revenue_series",
                help="أدخل القيم مفصولة بفواصل أو أسطر." if is_ar else "Enter values separated by commas or new lines.",
            )
        with schedule_col2:
            cost_schedule_text = st.text_area(
                "التكاليف لكل شهر" if is_ar else "Costs for each month",
                value=default_cost_schedule,
                key="mcf_cost_series",
                help="أدخل القيم مفصولة بفواصل أو أسطر." if is_ar else "Enter values separated by commas or new lines.",
            )
        try:
            monthly_revenues = parse_monthly_series("monthly_revenues", revenue_schedule_text, int(months))
            monthly_costs = parse_monthly_series("monthly_costs", cost_schedule_text, int(months))
        except ValueError as exc:
            schedule_error = exc
            monthly_revenues = []
            monthly_costs = []
    m_wc_method = st.selectbox(
        "طريقة تقدير رأس المال العامل" if is_ar else "Working-capital method",
        options=[0, 1],
        format_func=lambda method: (
            ("نسبة من الإيرادات" if is_ar else "Revenue percentage")
            if method == 0 else
            ("دورة التشغيل: العملاء والمخزون والموردون" if is_ar else "Operating cycle: receivables, inventory and payables")
        ),
        key="mcf_wc_method",
    )
    if m_wc_method == 0:
        m_wc = st.number_input(
            "رأس المال العامل (% من الإيراد)" if is_ar else "Working capital (% of revenue)",
            min_value=0.0, max_value=100.0, value=10.0, key="mcf_wc",
        )
        m_receivables_days = m_inventory_days = m_payable_days = 0.0
    else:
        m_wc = 0.0
        days_col1, days_col2, days_col3 = st.columns(3)
        with days_col1:
            m_receivables_days = st.number_input(
                "أيام تحصيل العملاء" if is_ar else "Receivables days",
                min_value=0.0, max_value=365.0, value=30.0, key="mcf_receivables_days",
            )
        with days_col2:
            m_inventory_days = st.number_input(
                "أيام المخزون" if is_ar else "Inventory days",
                min_value=0.0, max_value=365.0, value=30.0, key="mcf_inventory_days",
            )
        with days_col3:
            m_payable_days = st.number_input(
                "أيام سداد الموردين" if is_ar else "Payables days",
                min_value=0.0, max_value=365.0, value=15.0, key="mcf_payable_days",
            )
    if schedule_error is not None:
        st.error(str(schedule_error))
    else:
        try:
            m_result = build_monthly_project_cash_flows(
                initial_investment,
                monthly_revenues,
                monthly_costs,
                working_capital_pct_revenue=m_wc / 100,
                receivables_days=m_receivables_days,
                inventory_days=m_inventory_days,
                payable_days=m_payable_days,
            )
            m_rate = (1 + discount_rate) ** (1 / 12) - 1
            st.metric("NPV" if not is_ar else "صافي القيمة الحالية", fmt_money(calculate_npv(m_result["cash_flows"], m_rate), currency))
            st.metric(
                "رأس المال العامل المبدئي" if is_ar else "Initial working capital",
                fmt_money(m_result["initial_working_capital"], currency),
            )
            st.dataframe(m_result["monthly_rows"], use_container_width=True, hide_index=True)
            st.caption(
                "في طريقة دورة التشغيل: رأس المال العامل = الذمم المدينة + المخزون − الذمم الدائنة. معدل الخصم الشهري مكافئ للمعدل السنوي؛ تظهر الموسمية فقط عند إدخال جدول شهري مخصص."
                if is_ar else
                "Operating-cycle working capital = receivables + inventory − payables. The monthly discount rate is equivalent to the annual rate; seasonality is reflected only when you provide a custom monthly schedule."
            )
        except ValueError as exc:
            st.error(str(exc))
