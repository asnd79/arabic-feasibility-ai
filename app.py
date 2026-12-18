import json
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
from core.project_io import apply_multi_crop_session_state, export_project, import_project
from app_ui.context import UiContext
from app_ui.cash_flow_tab import render_cash_flow_tab
from app_ui.break_even_tab import render_break_even_tab
from app_ui.scenarios_tab import render_scenarios_tab
from app_ui.sensitivity_tab import render_sensitivity_tab
from app_ui.advanced_model_tab import render_advanced_model_tab
from app_ui.monthly_cash_flow_tab import render_monthly_cash_flow_tab
from app_ui.agriculture_tab import render_agriculture_tab
from app_ui.manufacturing_tab import render_manufacturing_tab
from app_ui.multi_crop_tab import render_multi_crop_tab

st.set_page_config(
    page_title="Arabic Feasibility AI",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Arabic Feasibility AI")
st.caption("Open-source feasibility analysis toolkit | أداة مفتوحة المصدر للتحليل المالي الأولي")

language = st.sidebar.selectbox("Language / اللغة", ["العربية", "English"])
is_ar = language == "العربية"

# Import is processed before project widgets are created so Streamlit can
# safely initialize their keyed values during this run.
st.sidebar.subheader("حفظ واستعادة المشروع" if is_ar else "Save and restore project")
uploaded_project = st.sidebar.file_uploader(
    "استيراد ملف مشروع JSON" if is_ar else "Import project JSON",
    type=["json"],
    key="project_upload",
)
if st.sidebar.button("استعادة المشروع" if is_ar else "Restore project", disabled=uploaded_project is None):
    try:
        restored_values = import_project(uploaded_project.getvalue())
        for field, value in restored_values.items():
            if field != "mc_crop_plans_json":
                st.session_state[field] = value
        apply_multi_crop_session_state(st.session_state, restored_values, is_ar=is_ar)
        st.sidebar.success("تمت استعادة بيانات المشروع." if is_ar else "Project inputs restored.")
        st.rerun()
    except ValueError as exc:
        st.sidebar.error(f"ملف المشروع غير صالح: {exc}" if is_ar else f"Invalid project file: {exc}")

def fmt_money(value, currency):
    return f"{value:,.2f} {currency}"

st.sidebar.header("مدخلات المشروع" if is_ar else "Project inputs")
currency = st.sidebar.text_input("العملة / Currency", value="USD", key="currency")
initial_investment = st.sidebar.number_input(
    "الاستثمار المبدئي" if is_ar else "Initial investment",
    min_value=0.0, value=50000.0, step=1000.0, key="initial_investment",
)
monthly_revenue = st.sidebar.number_input(
    "الإيرادات الشهرية" if is_ar else "Monthly revenue",
    min_value=0.0, value=12000.0, step=500.0, key="monthly_revenue",
)
monthly_costs = st.sidebar.number_input(
    "التكاليف التشغيلية الشهرية" if is_ar else "Monthly operating costs",
    min_value=0.0, value=8000.0, step=500.0, key="monthly_costs",
)
project_years = st.sidebar.number_input(
    "عمر المشروع (سنوات)" if is_ar else "Project life (years)",
    min_value=1, max_value=30, value=5, step=1, key="project_years",
)
discount_rate_pct = st.sidebar.number_input(
    "معدل الخصم السنوي (%)" if is_ar else "Annual discount rate (%)",
    min_value=0.0, max_value=100.0, value=15.0, step=0.5, key="discount_rate_pct",
)
discount_rate = discount_rate_pct / 100

st.sidebar.subheader("بيانات نقطة التعادل" if is_ar else "Break-even inputs")
fixed_costs = st.sidebar.number_input(
    "التكاليف الثابتة الشهرية" if is_ar else "Monthly fixed costs",
    min_value=0.0, value=5000.0, step=250.0, key="fixed_costs",
)
selling_price = st.sidebar.number_input(
    "سعر بيع الوحدة" if is_ar else "Selling price per unit",
    min_value=0.0, value=100.0, step=5.0, key="selling_price",
)
variable_cost = st.sidebar.number_input(
    "التكلفة المتغيرة للوحدة" if is_ar else "Variable cost per unit",
    min_value=0.0, value=60.0, step=5.0, key="variable_cost",
)

profit = calculate_profit(monthly_revenue, monthly_costs)
monthly_profit = profit["monthly_profit"]
annual_profit = profit["annual_profit"]
cash_flows = calculate_cash_flows(initial_investment, annual_profit, int(project_years))
npv = calculate_npv(cash_flows, discount_rate)
irr = calculate_irr(cash_flows)
irr_signs = [1 if value > 0 else -1 for value in cash_flows if value != 0]
irr_sign_changes = sum(
    irr_signs[index] != irr_signs[index - 1]
    for index in range(1, len(irr_signs))
)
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
if irr is None and irr_sign_changes > 1:
    st.caption(
        "لم يُعرض IRR لأن التدفقات النقدية تتضمن أكثر من تغير في الإشارة؛ قد توجد جذور متعددة أو معدل عائد مضلل. راجع NPV وجدول التدفقات."
        if is_ar else
        "IRR is withheld because cash flows have multiple sign changes; multiple roots or a misleading rate may exist. Review NPV and the cash-flow timeline."
    )

tabs = st.tabs(
    ["التدفقات النقدية", "نقطة التعادل", "تحليل السيناريوهات", "تحليل الحساسية", "النموذج المالي المتقدم", "التدفقات الشهرية", "النموذج الزراعي", "النموذج الصناعي", "الزراعة متعددة المحاصيل"]
    if is_ar else
    ["Cash flow", "Break-even", "Scenarios", "Sensitivity", "Advanced model", "Monthly cash flow", "Agriculture model", "Manufacturing model", "Multi-crop agriculture"]
)

ctx = UiContext(
    break_even_units=break_even_units,
    cash_flows=cash_flows,
    currency=currency,
    discount_rate=discount_rate,
    discount_rate_pct=discount_rate_pct,
    fmt_money=fmt_money,
    initial_investment=initial_investment,
    is_ar=is_ar,
    monthly_costs=monthly_costs,
    monthly_revenue=monthly_revenue,
    project_years=project_years,
    selling_price=selling_price,
    variable_cost=variable_cost,
)

with tabs[0]:
    render_cash_flow_tab(ctx)

with tabs[1]:
    render_break_even_tab(ctx)

with tabs[2]:
    render_scenarios_tab(ctx)

with tabs[3]:
    render_sensitivity_tab(ctx)

with tabs[4]:
    render_advanced_model_tab(ctx)

with tabs[5]:
    render_monthly_cash_flow_tab(ctx)

with tabs[6]:
    render_agriculture_tab(ctx)

with tabs[7]:
    render_manufacturing_tab(ctx)

with tabs[8]:
    render_multi_crop_tab(ctx)
with st.expander("الافتراضات والقيود" if is_ar else "Assumptions and limitations"):
    limitations = [
        "يعرض النموذج الأساسي ربحاً تشغيلياً سنوياً ثابتاً طوال عمر المشروع.",
        "النموذج الأساسي لا يشمل الضرائب أو التمويل أو الإهلاك أو رأس المال العامل أو القيمة التخريدية؛ وتتوفر بعض هذه البنود في تبويب النموذج المالي المتقدم بافتراضات مبسطة.",
        "جدول القرض منفصل عن التدفقات النقدية الحرة للمشروع، ولا ينبغي جمعهما دون بناء نموذج تدفقات حقوق ملكية مستقل.",
        "نقطة التعادل تعتمد على التكاليف الثابتة وسعر البيع والتكلفة المتغيرة التي يدخلها المستخدم بشكل مستقل.",
        "النتائج تقديرية ويجب مراجعتها بواسطة مختص قبل اتخاذ قرار استثماري.",
    ] if is_ar else [
        "The starter model assumes constant annual operating profit over the project life.",
        "The starter model excludes taxes, financing, depreciation, working capital, and salvage value; selected items are available in the advanced tab under simplified assumptions.",
        "The loan schedule is separate from unlevered project free cash flows; do not combine them without a dedicated equity cash-flow model.",
        "Break-even uses separately entered fixed costs, selling price, and variable cost per unit.",
        "Estimates should be reviewed by a qualified professional before investment decisions.",
    ]
    for item in limitations:
        st.markdown(f"- {item}")

# Export only the application's allow-listed input fields; no calculated or
# session-internal values are included in the portable project file.
project_profile = {
    field: st.session_state[field]
    for field in (
        "currency", "initial_investment", "monthly_revenue", "monthly_costs",
        "project_years", "discount_rate_pct", "fixed_costs", "selling_price",
        "variable_cost", "adv_revenue", "adv_costs", "adv_tax", "adv_growth",
        "adv_cost_growth",
        "adv_asset", "adv_salvage", "adv_life", "adv_wc", "adv_maintenance_capex", "adv_maintenance_schedule", "adv_tax_loss_cf", "adv_loan",
        "adv_rate", "adv_term",
        "mfg_capacity", "mfg_utilization", "mfg_price", "mfg_variable_cost",
        "mfg_fixed_costs", "mcf_months", "mcf_revenue", "mcf_costs",
        "mcf_schedule_mode", "mcf_revenue_series", "mcf_cost_series",
        "mcf_wc_method", "mcf_wc", "mcf_receivables_days",
        "mcf_inventory_days", "mcf_payable_days", "report_project_name",
        "mc_crop_count", "mc_available_land", "mc_shared_fixed",
    )
    if field in st.session_state
}
project_profile["mc_crop_plans_json"] = json.dumps([
    {
        "crop_name": st.session_state[f"mc_name_{index}"],
        "cultivated_area_hectares": st.session_state[f"mc_area_{index}"],
        "yield_tonnes_per_hectare_per_cycle": st.session_state[f"mc_yield_{index}"],
        "crop_cycles_per_year": int(st.session_state[f"mc_cycles_{index}"]),
        "selling_price_per_tonne": st.session_state[f"mc_price_{index}"],
        "variable_costs_per_hectare_per_cycle": {
            "other": st.session_state[f"mc_variable_{index}"]
        },
    }
    for index in range(int(st.session_state.get("mc_crop_count", 2)))
    if all(
        f"mc_{field}_{index}" in st.session_state
        for field in ("name", "area", "yield", "cycles", "price", "variable")
    )
], ensure_ascii=False)
try:
    st.sidebar.download_button(
        "تنزيل ملف المشروع JSON" if is_ar else "Download project JSON",
        data=export_project(project_profile),
        file_name="arabic_feasibility_project.json",
        mime="application/json",
        use_container_width=True,
    )
except ValueError as exc:
    st.sidebar.error(f"تعذر حفظ ملف المشروع: {exc}" if is_ar else f"Could not export project: {exc}")

st.divider()
st.caption("Arabic Feasibility AI · Open source · MIT License")
