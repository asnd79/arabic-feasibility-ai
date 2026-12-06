import streamlit as st

from core.financial_engine import (
    calculate_break_even,
    calculate_cash_flows,
    calculate_irr,
    calculate_npv,
    calculate_payback,
    calculate_profit,
    calculate_roi,
)
from core.scenarios import compare_scenarios
from core.sensitivity import calculate_sensitivity

st.set_page_config(
    page_title="Arabic Feasibility AI",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Arabic Feasibility AI")
st.caption("Open-source feasibility analysis toolkit | أداة مفتوحة المصدر للتحليل المالي الأولي")

language = st.sidebar.selectbox("Language / اللغة", ["العربية", "English"])
is_ar = language == "العربية"

def fmt_money(value, currency):
    return f"{value:,.2f} {currency}"

st.sidebar.header("مدخلات المشروع" if is_ar else "Project inputs")
currency = st.sidebar.text_input("العملة / Currency", value="USD")
initial_investment = st.sidebar.number_input(
    "الاستثمار المبدئي" if is_ar else "Initial investment",
    min_value=0.0, value=50000.0, step=1000.0,
)
monthly_revenue = st.sidebar.number_input(
    "الإيرادات الشهرية" if is_ar else "Monthly revenue",
    min_value=0.0, value=12000.0, step=500.0,
)
monthly_costs = st.sidebar.number_input(
    "التكاليف التشغيلية الشهرية" if is_ar else "Monthly operating costs",
    min_value=0.0, value=8000.0, step=500.0,
)
project_years = st.sidebar.number_input(
    "عمر المشروع (سنوات)" if is_ar else "Project life (years)",
    min_value=1, max_value=30, value=5, step=1,
)
discount_rate_pct = st.sidebar.number_input(
    "معدل الخصم السنوي (%)" if is_ar else "Annual discount rate (%)",
    min_value=0.0, max_value=100.0, value=15.0, step=0.5,
)
discount_rate = discount_rate_pct / 100

st.sidebar.subheader("بيانات نقطة التعادل" if is_ar else "Break-even inputs")
fixed_costs = st.sidebar.number_input(
    "التكاليف الثابتة الشهرية" if is_ar else "Monthly fixed costs",
    min_value=0.0, value=5000.0, step=250.0,
)
selling_price = st.sidebar.number_input(
    "سعر بيع الوحدة" if is_ar else "Selling price per unit",
    min_value=0.0, value=100.0, step=5.0,
)
variable_cost = st.sidebar.number_input(
    "التكلفة المتغيرة للوحدة" if is_ar else "Variable cost per unit",
    min_value=0.0, value=60.0, step=5.0,
)

profit = calculate_profit(monthly_revenue, monthly_costs)
monthly_profit = profit["monthly_profit"]
annual_profit = profit["annual_profit"]
cash_flows = calculate_cash_flows(initial_investment, annual_profit, int(project_years))
npv = calculate_npv(cash_flows, discount_rate)
irr = calculate_irr(cash_flows)
roi = calculate_roi(annual_profit, initial_investment)
payback = calculate_payback(initial_investment, monthly_profit)
break_even_units = calculate_break_even(fixed_costs, selling_price, variable_cost)

st.info(
    "نموذج أولي للتقييم المالي وليس بديلاً عن دراسة جدوى متكاملة أو مراجعة مختص."
    if is_ar else
    "An early financial assessment tool, not a substitute for a complete feasibility study or professional review."
)

st.subheader("ملخص النتائج المالية" if is_ar else "Financial summary")
metrics = st.columns(3)
metrics[0].metric("الربح التشغيلي الشهري" if is_ar else "Monthly operating profit", fmt_money(monthly_profit, currency))
metrics[1].metric("الربح التشغيلي السنوي" if is_ar else "Annual operating profit", fmt_money(annual_profit, currency))
metrics[2].metric("العائد السنوي ROI" if is_ar else "Annual ROI", f"{roi:,.2f}%" if roi is not None else "N/A")

metrics2 = st.columns(3)
metrics2[0].metric(
    "فترة الاسترداد" if is_ar else "Payback period",
    f"{payback:,.1f} " + ("شهر" if is_ar else "months") if payback is not None else ("غير متاح" if is_ar else "N/A"),
)
metrics2[1].metric("صافي القيمة الحالية NPV" if is_ar else "Net present value (NPV)", fmt_money(npv, currency))
metrics2[2].metric("معدل العائد الداخلي IRR" if is_ar else "Internal rate of return (IRR)", f"{irr * 100:,.2f}%" if irr is not None else ("غير متاح" if is_ar else "N/A"))

tabs = st.tabs(
    ["التدفقات النقدية", "نقطة التعادل", "تحليل السيناريوهات", "تحليل الحساسية"]
    if is_ar else
    ["Cash flow", "Break-even", "Scenarios", "Sensitivity"]
)

with tabs[0]:
    st.subheader("التدفقات النقدية السنوية" if is_ar else "Annual cash flow")
    cumulative = 0.0
    rows = []
    for year, flow in enumerate(cash_flows):
        cumulative += flow
        rows.append({
            ("السنة" if is_ar else "Year"): year,
            ("التدفق النقدي" if is_ar else "Cash flow"): round(flow, 2),
            ("التدفق التراكمي" if is_ar else "Cumulative cash flow"): round(cumulative, 2),
        })
    st.dataframe(rows, use_container_width=True, hide_index=True)
    chart_data = {
        ("التدفق النقدي" if is_ar else "Cash flow"): cash_flows,
        ("التدفق التراكمي" if is_ar else "Cumulative cash flow"): [
            sum(cash_flows[:i + 1]) for i in range(len(cash_flows))
        ],
    }
    st.line_chart(chart_data)

with tabs[1]:
    st.subheader("حساب نقطة التعادل" if is_ar else "Break-even calculation")
    if break_even_units is None:
        st.warning(
            "تعذر الحساب: يجب أن يكون سعر البيع أكبر من التكلفة المتغيرة للوحدة."
            if is_ar else
            "Cannot calculate: selling price must exceed variable cost per unit."
        )
    else:
        st.metric("وحدات التعادل شهرياً" if is_ar else "Break-even units per month", f"{break_even_units:,.2f}")
        st.caption(
            "عدد الوحدات اللازم بيعها شهرياً لتغطية التكاليف الثابتة، وفق المدخلات."
            if is_ar else
            "Units that must be sold each month to cover fixed costs, based on the supplied inputs."
        )
    st.write(
        f"هامش المساهمة للوحدة: {selling_price - variable_cost:,.2f} {currency}"
        if is_ar else
        f"Unit contribution margin: {selling_price - variable_cost:,.2f} {currency}"
    )

with tabs[2]:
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

with tabs[3]:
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

with st.expander("الافتراضات والقيود" if is_ar else "Assumptions and limitations"):
    limitations = [
        "يفترض النموذج ثبات الربح التشغيلي السنوي طوال عمر المشروع.",
        "لا يشمل الضرائب أو التمويل أو الإهلاك أو رأس المال العامل أو القيمة التخريدية.",
        "نقطة التعادل تعتمد على التكاليف الثابتة وسعر البيع والتكلفة المتغيرة التي يدخلها المستخدم بشكل مستقل.",
        "النتائج تقديرية ويجب مراجعتها بواسطة مختص قبل اتخاذ قرار استثماري.",
    ] if is_ar else [
        "The model assumes constant annual operating profit over the project life.",
        "It excludes taxes, financing, depreciation, working capital, and salvage value.",
        "Break-even uses separately entered fixed costs, selling price, and variable cost per unit.",
        "Estimates should be reviewed by a qualified professional before investment decisions.",
    ]
    for item in limitations:
        st.markdown(f"- {item}")

st.divider()
st.caption("Arabic Feasibility AI · Open source · MIT License")
