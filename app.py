import json
from datetime import datetime, timezone

import streamlit as st

from core.evidence import EVIDENCE_TYPES, SOURCED_TYPES, validate_evidence_record
from core.reporting import build_assumption_register_rows, build_excel_report, build_evidence_register_rows, build_financial_interpretation_rows, build_pdf_report
from core.source_catalog import find_sources, ingestion_readiness_report, load_source_registry
from core.decision_readiness import REQUIRED_REVIEW_CHECKS, evaluate_decision_readiness
from core.monthly_cash_flow import build_monthly_project_cash_flows, parse_monthly_series
from core.agriculture_model import calculate_agriculture_economics
from core.multi_crop_agriculture import calculate_multi_crop_economics
from core.manufacturing_model import calculate_manufacturing_economics
from core.financing_model import calculate_financing_metrics, derive_operating_cfads, parse_maintenance_capex_schedule
from core.project_io import (
    apply_multi_crop_session_state,
    export_project,
    import_project,
)

from core.advanced_model import (
    build_project_cash_flows,
    calculate_straight_line_depreciation,
)
from core.financial_engine import (
    calculate_break_even,
    calculate_cash_flows,
    calculate_irr,
    calculate_npv,
    calculate_payback,
    calculate_payback_from_cash_flows,
    calculate_profit,
    calculate_roi,
)
from core.scenarios import compare_scenarios
from core.risk_analysis import analyze_probability_weighted_scenarios
from core.sensitivity import calculate_project_npv_sensitivity, calculate_sensitivity
from core.study_sections import (
    SECTION_DEFINITIONS, SECTION_SOURCE_TOPICS,
    build_study_section_detail_rows, build_study_section_summary_rows,
    evaluate_study_sections,
)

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
        restored_study_sections = json.loads(restored_values.get("study_sections_json", "{}"))
        for section_id, definition in SECTION_DEFINITIONS.items():
            section_data = restored_study_sections.get(section_id, {})
            responses = section_data.get("responses", {}) if isinstance(section_data, dict) else {}
            evidence_by_field = section_data.get("evidence_by_field", {}) if isinstance(section_data, dict) else {}
            for field_id, _, _ in definition["fields"]:
                response_key = f"study_{section_id}_{field_id}_response"
                evidence_key = f"study_{section_id}_{field_id}_evidence"
                st.session_state[response_key] = responses.get(field_id, "")
                linked_ids = evidence_by_field.get(field_id, [])
                st.session_state[evidence_key] = ", ".join(linked_ids) if isinstance(linked_ids, list) else ""
        st.sidebar.success("تمت استعادة بيانات المشروع." if is_ar else "Project inputs restored.")
        st.rerun()
    except ValueError as exc:
        st.sidebar.error(f"ملف المشروع غير صالح: {exc}" if is_ar else f"Invalid project file: {exc}")

def fmt_money(value, currency):
    return f"{value:,.2f} {currency}"


def prefill_evidence_source_fields():
    """Prefill provenance fields from a curated official-source entry."""
    selected_id = st.session_state.get("evidence_source_choice", "manual")
    if selected_id == "manual":
        st.session_state["evidence_source_id"] = ""
        return
    try:
        registry = load_source_registry()
        selected = next(
            (item for item in registry["sources"] if item["source_id"] == selected_id),
            None,
        )
        if selected is None:
            return
        st.session_state["evidence_source_id"] = selected["source_id"]
        st.session_state["evidence_publisher"] = selected["institution"]
        st.session_state["evidence_source_url"] = (
            selected.get("data_page") or selected["landing_page"]
        )
        st.session_state["evidence_update_frequency"] = (
            selected.get("update_frequency") or ("غير محددة" if is_ar else "Unknown")
        )
        st.session_state["evidence_license_status"] = selected["license_status"]
    except (ValueError, OSError):
        return


def collect_study_sections_from_state():
    """Collect the latest widget values, falling back to saved JSON on restore."""
    try:
        stored = json.loads(st.session_state.get("study_sections_json", "{}"))
        if not isinstance(stored, dict):
            stored = {}
    except (ValueError, TypeError, json.JSONDecodeError):
        stored = {}
    sections = {}
    for section_id, definition in SECTION_DEFINITIONS.items():
        saved = stored.get(section_id, {})
        saved_responses = saved.get("responses", {}) if isinstance(saved, dict) else {}
        saved_links = saved.get("evidence_by_field", {}) if isinstance(saved, dict) else {}
        responses = {}
        evidence_by_field = {}
        for field_id, _, _ in definition["fields"]:
            response_key = f"study_{section_id}_{field_id}_response"
            evidence_key = f"study_{section_id}_{field_id}_evidence"
            responses[field_id] = st.session_state.get(
                response_key, saved_responses.get(field_id, "")
            )
            saved_ids = saved_links.get(field_id, [])
            saved_text = ", ".join(saved_ids) if isinstance(saved_ids, list) else ""
            raw_ids = st.session_state.get(evidence_key, saved_text)
            evidence_by_field[field_id] = [
                item.strip() for item in raw_ids.split(",") if item.strip()
            ] if isinstance(raw_ids, str) else []
        sections[section_id] = {
            "responses": responses,
            "evidence_by_field": evidence_by_field,
        }
    return sections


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
    ["التدفقات النقدية", "نقطة التعادل", "تحليل السيناريوهات", "تحليل الحساسية", "النموذج المالي المتقدم", "التدفقات الشهرية", "النموذج الزراعي", "النموذج الصناعي", "الزراعة متعددة المحاصيل", "مصادر البيانات", "جاهزية القرار", "أقسام دراسة الجدوى"]
    if is_ar else
    ["Cash flow", "Break-even", "Scenarios", "Sensitivity", "Advanced model", "Monthly cash flow", "Agriculture model", "Manufacturing model", "Multi-crop agriculture", "Data sources", "Decision readiness", "Feasibility study sections"]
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

    st.divider()
    st.subheader("تحليل المخاطر المرجح بالاحتمالات" if is_ar else "Probability-weighted risk analysis")
    st.caption(
        "أدخل تقديرك لاحتمال كل سيناريو. هذه الاحتمالات افتراضات منك وليست توقعات يولدها النظام. يجب أن يكون مجموعها 100%."
        if is_ar else
        "Enter your estimated probability for each scenario. These are your assumptions, not model-generated forecasts. The total must equal 100%."
    )
    probability_cols = st.columns(3)
    probability_values = {}
    probability_defaults = {"optimistic": 25, "base": 50, "pessimistic": 25}
    for col, key in zip(probability_cols, ("optimistic", "base", "pessimistic")):
        with col:
            probability_values[key] = st.number_input(
                f"احتمال {scenario_names[key]} (%)" if is_ar else f"{scenario_names[key]} probability (%)",
                min_value=0, max_value=100, value=probability_defaults[key], step=5,
                key=f"risk_probability_{key}",
            )
    probability_total = sum(probability_values.values())
    risk_result = None
    if probability_total != 100:
        st.warning(
            f"مجموع الاحتمالات الحالي {probability_total}%. يجب أن يساوي 100% لإجراء التحليل."
            if is_ar else
            f"Current probability total is {probability_total}%. It must equal 100% to run the analysis."
        )
    else:
        risk_scenarios = []
        for key in ("optimistic", "base", "pessimistic"):
            scenario = scenarios[key]
            annual_scenario_profit = scenario["annual_profit"]
            scenario_cash_flows = calculate_cash_flows(
                initial_investment, annual_scenario_profit, int(project_years)
            )
            risk_scenarios.append({
                "name": key,
                "probability": probability_values[key] / 100,
                "cash_flows": scenario_cash_flows,
            })
        try:
            risk_result = analyze_probability_weighted_scenarios(
                risk_scenarios, discount_rate
            )
            risk_metrics = st.columns(3)
            risk_metrics[0].metric(
                "NPV المتوقع" if is_ar else "Expected NPV",
                fmt_money(risk_result["expected_npv"], currency),
            )
            risk_metrics[1].metric(
                "احتمال NPV سالب" if is_ar else "Probability of negative NPV",
                f"{risk_result['probability_of_negative_npv']:.1%}",
            )
            risk_metrics[2].metric(
                "الانحراف المعياري لـ NPV" if is_ar else "NPV standard deviation",
                fmt_money(risk_result["npv_standard_deviation"], currency),
            )
            risk_rows = []
            for result in risk_result["scenarios"]:
                risk_rows.append({
                    ("السيناريو" if is_ar else "Scenario"): scenario_names[result["name"]],
                    ("الاحتمال" if is_ar else "Probability"): f"{result['probability']:.0%}",
                    ("صافي القيمة الحالية" if is_ar else "Net present value"): round(result["npv"], 2),
                })
            st.dataframe(risk_rows, use_container_width=True, hide_index=True)
            st.caption(
                "النتائج مشروطة بالتدفقات النقدية ومعدل الخصم والاحتمالات التي أدخلتها؛ لا تمثل ضماناً أو تنبؤاً إحصائياً."
                if is_ar else
                "Results are conditional on the supplied cash flows, discount rate, and probabilities; they are not a guarantee or statistical forecast."
            )
        except ValueError as exc:
            st.error(f"تعذر حساب تحليل المخاطر: {exc}" if is_ar else f"Risk analysis could not be calculated: {exc}")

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


with tabs[4]:
    st.subheader("النموذج المالي المتقدم" if is_ar else "Advanced financial model")
    st.caption(
        "يعرض التدفقات النقدية الحرة للمشروع قبل التمويل، بينما يظهر جدول القرض بشكل مستقل."
        if is_ar else
        "Shows unlevered project free cash flows, with the loan schedule presented separately."
    )

    left, right = st.columns(2)
    with left:
        adv_revenue = st.number_input(
            "إيرادات السنة الأولى" if is_ar else "Year 1 revenue",
            min_value=0.0, value=float(monthly_revenue * 12), step=1000.0, key="adv_revenue",
        )
        adv_costs = st.number_input(
            "تكاليف التشغيل السنوية" if is_ar else "Annual operating costs",
            min_value=0.0, value=float(monthly_costs * 12), step=1000.0, key="adv_costs",
        )
        adv_tax_pct = st.number_input(
            "معدل الضريبة (%)" if is_ar else "Tax rate (%)",
            min_value=0.0, max_value=100.0, value=20.0, step=1.0, key="adv_tax",
        )
        adv_growth_pct = st.number_input(
            "نمو الإيرادات السنوي (%)" if is_ar else "Annual revenue growth (%)",
            min_value=-99.0, max_value=300.0, value=5.0, step=1.0, key="adv_growth",
        )
        adv_cost_growth_pct = st.number_input(
            "نمو تكاليف التشغيل السنوي (%)" if is_ar else "Annual operating cost growth (%)",
            min_value=-99.0, max_value=300.0, value=0.0, step=1.0, key="adv_cost_growth",
        )
    with right:
        adv_asset_cost = st.number_input(
            "تكلفة الأصول القابلة للإهلاك" if is_ar else "Depreciable asset cost",
            min_value=0.0, value=float(initial_investment), step=1000.0, key="adv_asset",
        )
        adv_salvage = st.number_input(
            "القيمة التخريدية للأصول" if is_ar else "Asset salvage value",
            min_value=0.0, value=0.0, step=500.0, key="adv_salvage",
        )
        adv_useful_life = st.number_input(
            "العمر الإنتاجي للأصول (سنوات)" if is_ar else "Asset useful life (years)",
            min_value=1, max_value=50, value=int(project_years), step=1, key="adv_life",
        )
        adv_wc_pct = st.number_input(
            "رأس المال العامل كنسبة من الإيرادات (%)" if is_ar else "Working capital as % of revenue",
            min_value=0.0, max_value=100.0, value=10.0, step=1.0, key="adv_wc",
        )
        adv_maintenance_capex = st.number_input(
            "الإنفاق الرأسمالي السنوي للصيانة (قيمة ثابتة لكل سنة)" if is_ar else "Annual maintenance capital expenditure (same amount each year)",
            min_value=0.0, value=0.0, step=500.0, key="adv_maintenance_capex",
            help="يُستخدم لتقدير CFADS وDSCR فقط، ولا يخصم مرة أخرى من التدفق النقدي الحر للمشروع." if is_ar else "Used in CFADS and DSCR only; it is not deducted again from project free cash flow.",
        )
        adv_maintenance_schedule = st.text_input(
            "جدول صيانة سنوي اختياري، قيمة لكل سنة وبالترتيب (مثال: 0, 5000, 12000)" if is_ar else
            "Optional annual maintenance schedule, one value per year in order (example: 0, 5000, 12000)",
            key="adv_maintenance_schedule",
            help="اتركه فارغاً لاستخدام المبلغ الثابت أعلاه. عند إدخاله يجب توفير قيمة غير سالبة لكل سنة من عمر المشروع. يطبق على CFADS/DSCR فقط." if is_ar else
            "Leave blank to use the fixed annual amount above. When populated, enter one non-negative value for every project year. Applied to CFADS/DSCR only.",
        )

    adv_loan, adv_rate, adv_term = st.columns(3)
    with adv_loan:
        loan_principal = st.number_input(
            "قيمة القرض" if is_ar else "Loan principal",
            min_value=0.0, value=0.0, step=1000.0, key="adv_loan",
        )
    with adv_rate:
        loan_rate_pct = st.number_input(
            "فائدة القرض السنوية (%)" if is_ar else "Annual loan interest (%)",
            min_value=0.0, max_value=100.0, value=10.0, step=0.5, key="adv_rate",
        )
    with adv_term:
        loan_term = st.number_input(
            "مدة القرض (سنوات)" if is_ar else "Loan term (years)",
            min_value=1, max_value=30, value=int(project_years), step=1, key="adv_term",
        )

    project_name = st.text_input("اسم المشروع" if is_ar else "Project name", value="مشروعي" if is_ar else "My project", key="report_project_name")
    advanced_result = None
    financing_result = None
    loan_rows = []
    try:
        annual_depreciation = calculate_straight_line_depreciation(
            adv_asset_cost, adv_salvage, int(adv_useful_life)
        )
        advanced_result = build_project_cash_flows(
            initial_investment=initial_investment,
            annual_revenue=adv_revenue,
            annual_operating_costs=adv_costs,
            project_years=int(project_years),
            tax_rate=adv_tax_pct / 100,
            annual_depreciation=annual_depreciation,
            working_capital_pct_revenue=adv_wc_pct / 100,
            annual_revenue_growth=adv_growth_pct / 100,
            salvage_value=adv_salvage,
            annual_operating_cost_growth=adv_cost_growth_pct / 100,
            depreciation_years=int(adv_useful_life),
        )
        advanced_flows = advanced_result["cash_flows"]
        adv_npv = calculate_npv(advanced_flows, discount_rate)
        adv_irr = calculate_irr(advanced_flows)
        adv_irr_signs = [1 if value > 0 else -1 for value in advanced_flows if value != 0]
        adv_irr_sign_changes = sum(
            adv_irr_signs[index] != adv_irr_signs[index - 1]
            for index in range(1, len(adv_irr_signs))
        )
        adv_payback = calculate_payback_from_cash_flows(advanced_flows)

        st.markdown(
            f"**الإهلاك السنوي:** {fmt_money(annual_depreciation, currency)}"
            if is_ar else
            f"**Annual depreciation:** {fmt_money(annual_depreciation, currency)}"
        )
        adv_metrics = st.columns(3)
        adv_metrics[0].metric(
            "صافي القيمة الحالية NPV" if is_ar else "Net present value (NPV)",
            fmt_money(adv_npv, currency),
        )
        adv_metrics[1].metric(
            "معدل العائد الداخلي IRR" if is_ar else "Internal rate of return (IRR)",
            f"{adv_irr * 100:,.2f}%" if adv_irr is not None else ("غير متاح" if is_ar else "N/A"),
        )
        if adv_irr is None and adv_irr_sign_changes > 1:
            st.caption(
                "لم يُعرض IRR للنموذج المتقدم لاحتمال تعدد الجذور في التدفقات النقدية غير التقليدية."
                if is_ar else
                "Advanced-model IRR is withheld because non-conventional cash flows may have multiple roots."
            )
        adv_metrics[2].metric(
            "فترة الاسترداد البسيطة" if is_ar else "Simple payback period",
            f"{adv_payback:,.1f} " + ("سنة" if is_ar else "years") if adv_payback is not None else ("غير متاح" if is_ar else "N/A"),
        )

        st.markdown("**التدفقات النقدية الحرة للمشروع**" if is_ar else "**Project free cash flows**")
        st.dataframe(advanced_result["annual_rows"], use_container_width=True, hide_index=True)
        st.line_chart({
            ("التدفق النقدي الحر" if is_ar else "Free cash flow"): advanced_flows,
        })

        st.markdown("**تحليل حساسية صافي القيمة الحالية NPV**" if is_ar else "**Project NPV sensitivity analysis**")
        try:
            npv_sensitivity = calculate_project_npv_sensitivity(
                initial_investment=initial_investment,
                annual_revenue=adv_revenue,
                annual_operating_costs=adv_costs,
                project_years=int(project_years),
                tax_rate=adv_tax_pct / 100,
                discount_rate=discount_rate,
                annual_depreciation=annual_depreciation,
                working_capital_pct_revenue=adv_wc_pct / 100,
                annual_revenue_growth=adv_growth_pct / 100,
                salvage_value=adv_salvage,
                annual_operating_cost_growth=adv_cost_growth_pct / 100,
                depreciation_years=int(adv_useful_life),
            )
            cost_labels = [f"{change:+.0%}" for change in npv_sensitivity["cost_changes"]]
            npv_rows = []
            for scenario in npv_sensitivity["scenarios"]:
                row = {
                    ("تغير الإيرادات" if is_ar else "Revenue change"):
                        f"{scenario['revenue_change']:+.0%}"
                }
                for label, value in zip(cost_labels, scenario["npvs"]):
                    row[f"{'تغير التكلفة' if is_ar else 'Cost change'} {label}"] = fmt_money(value, currency)
                npv_rows.append(row)
            st.dataframe(npv_rows, use_container_width=True, hide_index=True)
            st.caption(
                "كل خلية تعرض NPV عند تغيير إيرادات السنة الأولى وتكاليف التشغيل الأساسية؛ بقية الافتراضات ومعدلات النمو ثابتة. قيمة 0%/0% تطابق NPV الأساسي."
                if is_ar else
                "Each cell shows NPV after shocking year-one revenue and base operating costs; all other assumptions and growth rates are held constant. The 0%/0% cell matches base NPV."
            )
        except ValueError as sensitivity_error:
            st.warning(
                f"تعذر حساب مصفوفة الحساسية لهذه القيم: {sensitivity_error}"
                if is_ar else
                f"NPV sensitivity could not be calculated for these inputs: {sensitivity_error}"
            )

        if loan_principal > 0:
            maintenance_capex_by_year = parse_maintenance_capex_schedule(
                adv_maintenance_schedule, int(project_years), adv_maintenance_capex
            )
            financing_result = calculate_financing_metrics(
                project_cash_flows=advanced_flows,
                loan_principal=loan_principal,
                annual_interest_rate=loan_rate_pct / 100,
                loan_term_years=int(loan_term),
                discount_rate=discount_rate,
                cfads_cash_flows=derive_operating_cfads([
                    {**row, "maintenance_capex": maintenance_capex_by_year[index]}
                    for index, row in enumerate(advanced_result["annual_rows"])
                ]),
            )
            loan_rows = financing_result["loan_schedule"]
            st.markdown("**تحليل التمويل وعائد المستثمر**" if is_ar else "**Financing and equity-return analysis**")
            finance_metrics = st.columns(4)
            finance_metrics[0].metric(
                "عائد حقوق المستثمر Equity IRR" if is_ar else "Equity IRR",
                f"{financing_result['equity_irr'] * 100:,.2f}%" if financing_result["equity_irr"] is not None else ("غير متاح" if is_ar else "N/A"),
            )
            finance_metrics[1].metric(
                "أدنى تغطية لخدمة الدين DSCR" if is_ar else "Minimum debt-service coverage (DSCR)",
                f"{financing_result['minimum_dscr']:.2f}x" if financing_result["minimum_dscr"] is not None else ("غير متاح" if is_ar else "N/A"),
            )
            finance_metrics[2].metric(
                "متوسط DSCR السنوي (متوسط حسابي)" if is_ar else "Average annual DSCR (arithmetic mean)",
                f"{financing_result['average_dscr']:.2f}x" if financing_result["average_dscr"] is not None else ("غير متاح" if is_ar else "N/A"),
            )
            finance_metrics[3].metric(
                "DSCR الإجمالي للفترة" if is_ar else "Period aggregate DSCR",
                f"{financing_result['aggregate_dscr']:.2f}x" if financing_result["aggregate_dscr"] is not None else ("غير متاح" if is_ar else "N/A"),
            )
            st.caption(
                "يُحسب DSCR من التدفق التشغيلي المتاح لخدمة الدين بعد الضريبة وتغير رأس المال العامل، مع استبعاد حصيلة بيع الأصل والتحرير النهائي لرأس المال العامل؛ المتوسط السنوي متوسط حسابي للنسب السنوية، أما الإجمالي فهو مجموع CFADS مقسوماً على مجموع خدمة الدين. وقد تختلف المعالجة حسب شروط الممول."
                if is_ar else
                "DSCR uses operating cash available for debt service after operating tax and working-capital movements, excluding salvage proceeds and terminal working-capital release. Average annual DSCR is the arithmetic mean of annual ratios; aggregate DSCR is total CFADS divided by total debt service. Lender definitions may differ."
            )
            equity_signs = [1 if value > 0 else -1 for value in financing_result["equity_cash_flows"] if value != 0]
            equity_sign_changes = sum(
                equity_signs[index] != equity_signs[index - 1]
                for index in range(1, len(equity_signs))
            )
            if financing_result["equity_irr"] is None and equity_sign_changes > 1:
                st.caption(
                    "لم يُعرض Equity IRR لاحتمال تعدد جذور التدفقات النقدية لحقوق المستثمر؛ راجع NPV وتدفقات المستثمر السنوية."
                    if is_ar else
                    "Equity IRR is withheld because investor cash flows have multiple sign changes; review NPV and the annual equity cash flows."
                )
            st.markdown("**جدول سداد القرض**" if is_ar else "**Loan repayment schedule**")
            st.dataframe(loan_rows, use_container_width=True, hide_index=True)
            finance_rows = [
                {
                    ("السنة" if is_ar else "Year"): row["year"],
                    ("تدفق المشروع" if is_ar else "Project cash flow"): fmt_money(row["project_cash_flow"], currency),
                    ("النقد المتاح لخدمة الدين" if is_ar else "CFADS"): fmt_money(row["cfads"], currency),
                    ("أصل الدين" if is_ar else "Principal"): fmt_money(row["principal"], currency),
                    ("الفائدة" if is_ar else "Interest"): fmt_money(row["interest"], currency),
                    ("خدمة الدين" if is_ar else "Debt service"): fmt_money(row["debt_service"], currency),
                    ("DSCR" if is_ar else "DSCR"): f"{row['dscr']:.2f}x" if row["dscr"] is not None else "N/A",
                    ("تدفق المستثمر" if is_ar else "Equity cash flow"): fmt_money(row["equity_cash_flow"], currency),
                }
                for row in financing_result["annual_rows"]
            ]
            st.markdown("**التدفقات النقدية للمستثمر وتغطية الدين**" if is_ar else "**Equity cash flows and debt coverage**")
            st.dataframe(finance_rows, use_container_width=True, hide_index=True)
        else:
            st.caption(
                "لم يتم إدخال قرض؛ يعرض النموذج عوائد المشروع دون تمويل."
                if is_ar else
                "No loan entered; project returns are shown on an unlevered basis."
            )
    except ValueError as exc:
        st.error(
            f"يرجى مراجعة المدخلات: {exc}" if is_ar else f"Please review the inputs: {exc}"
        )

    st.warning(
        "تنبيه: نموذج الضريبة مبسط، ولا يرحّل الخسائر الضريبية بين السنوات، ولا يحسب ضريبة التصرف في الأصل أو قواعد الإهلاك الضريبية المحلية، ولا يمثل تشريعاً ضريبياً لدولة بعينها. يتوقف الإهلاك بعد العمر الإنتاجي المدخل للأصل. فترة الاسترداد بسيطة وغير مخصومة."
        if is_ar else
        "Note: taxation is simplified; tax losses are not carried forward; disposal taxes and jurisdiction-specific tax depreciation are not modeled. Depreciation stops after the entered asset useful life. This is not a country-specific tax model. Payback is simple and undiscounted."
    )

    if advanced_result is not None:
        report_summary = {
            ("أساس التدفقات" if is_ar else "Cash-flow basis"): "تدفقات المشروع قبل التمويل" if is_ar else "Unlevered project cash flows",
            ("حالة التقرير" if is_ar else "Report status"): "تقييم مالي أولي — مدخلات المستخدم" if is_ar else "Preliminary financial assessment — user inputs",
            ("صافي القيمة الحالية NPV" if is_ar else "Net present value (NPV)"): round(adv_npv, 2),
            ("الإهلاك السنوي المحسوب" if is_ar else "Calculated annual depreciation"): fmt_money(annual_depreciation, currency),
            ("معدل العائد الداخلي IRR" if is_ar else "Internal rate of return (IRR)"): f"{adv_irr * 100:.2f}%" if adv_irr is not None else ("غير متاح" if is_ar else "N/A"),
            ("فترة الاسترداد البسيطة" if is_ar else "Simple payback period"): f"{adv_payback:.2f} " + ("سنة" if is_ar else "years") if adv_payback is not None else ("غير متاح" if is_ar else "N/A"),
        }
        if risk_result is not None:
            report_summary.update({
                ("صافي القيمة الحالية المتوقع" if is_ar else "Probability-weighted expected NPV"): round(risk_result["expected_npv"], 2),
                ("احتمال صافي قيمة حالية سالب" if is_ar else "Probability of negative NPV"): f'{risk_result["probability_of_negative_npv"]:.1%}',
                ("انحراف NPV المعياري" if is_ar else "NPV standard deviation"): round(risk_result["npv_standard_deviation"], 2),
                ("تنبيه المخاطر" if is_ar else "Risk interpretation"): (
                    "الاحتمالات مدخلات المستخدم وليست توقعات." if is_ar else
                    "Probabilities are user inputs, not forecasts."
                ),
            })
        if financing_result is not None:
            report_summary.update({
                ("معدل عائد حقوق المستثمر Equity IRR" if is_ar else "Equity IRR"): f"{financing_result['equity_irr'] * 100:.2f}%" if financing_result["equity_irr"] is not None else ("غير متاح" if is_ar else "N/A"),
                ("أدنى DSCR" if is_ar else "Minimum DSCR"): f"{financing_result['minimum_dscr']:.2f}x" if financing_result["minimum_dscr"] is not None else ("غير متاح" if is_ar else "N/A"),
                ("متوسط DSCR السنوي (متوسط حسابي)" if is_ar else "Average annual DSCR (arithmetic mean)"): f"{financing_result['average_dscr']:.2f}x" if financing_result["average_dscr"] is not None else ("غير متاح" if is_ar else "N/A"),
                ("DSCR الإجمالي للفترة" if is_ar else "Period aggregate DSCR"): f"{financing_result['aggregate_dscr']:.2f}x" if financing_result["aggregate_dscr"] is not None else ("غير متاح" if is_ar else "N/A"),
                ("إجمالي الفوائد" if is_ar else "Total interest"): round(financing_result["total_interest"], 2),
            })
        # Include the sector model in client exports, using the same
        # validated engine as the interactive manufacturing tab.
        manufacturing_report = calculate_manufacturing_economics(
            st.session_state.get("mfg_capacity", 10000.0),
            st.session_state.get("mfg_utilization", 75.0) / 100,
            st.session_state.get("mfg_price", 100.0),
            st.session_state.get("mfg_variable_cost", 60.0),
            st.session_state.get("mfg_fixed_costs", 200000.0),
        )
        manufacturing_title = "نموذج التصنيع التوضيحي المستقل" if is_ar else "Illustrative standalone manufacturing model"
        manufacturing_rows = [
            {
                ("المؤشر" if is_ar else "Metric"): label,
                ("القيمة" if is_ar else "Value"): value,
            }
            for label, value in [
                ("الطاقة الإنتاجية السنوية" if is_ar else "Installed annual capacity", manufacturing_report["annual_production_units"] + manufacturing_report["unused_capacity_units"]),
                ("الإنتاج السنوي" if is_ar else "Annual production", manufacturing_report["annual_production_units"]),
                ("نسبة استغلال الطاقة" if is_ar else "Capacity utilization", f'{st.session_state.get("mfg_utilization", 75.0):.2f}%'),
                ("الإيرادات السنوية" if is_ar else "Annual revenue", fmt_money(manufacturing_report["annual_revenue"], currency)),
                ("التكاليف المتغيرة" if is_ar else "Variable costs", fmt_money(manufacturing_report["annual_variable_costs"], currency)),
                ("التكاليف الثابتة" if is_ar else "Fixed costs", fmt_money(manufacturing_report["annual_fixed_costs"], currency)),
                ("الربح التشغيلي" if is_ar else "Operating profit", fmt_money(manufacturing_report["annual_operating_profit"], currency)),
                ("وحدات التعادل" if is_ar else "Break-even units", manufacturing_report["break_even_units"] if manufacturing_report["break_even_units"] is not None else ("غير متاح" if is_ar else "N/A")),
                ("استغلال الطاقة عند التعادل" if is_ar else "Break-even utilization", f'{manufacturing_report["break_even_utilization_rate"]:.2%}' if manufacturing_report["break_even_utilization_rate"] is not None else ("غير متاح" if is_ar else "N/A")),
                ("هامش الأمان" if is_ar else "Margin of safety", f'{manufacturing_report["margin_of_safety_pct"]:.2f}%' if manufacturing_report["margin_of_safety_pct"] is not None else ("غير متاح" if is_ar else "N/A")),
            ]
        ]
        additional_report_tables = {manufacturing_title: manufacturing_rows}

        # Attach structured market/technical/operational/legal sections to both
        # exports. Invalid evidence input is disclosed rather than guessed.
        try:
            stored_study_sections = collect_study_sections_from_state()
            stored_study_evidence = json.loads(st.session_state.get("decision_evidence_json", "[]"))
            study_evaluation = evaluate_study_sections(
                stored_study_sections, stored_study_evidence
            )
            study_summary_title = "ملخص أقسام دراسة الجدوى" if is_ar else "Feasibility study section status"
            study_detail_title = "تفاصيل الدراسة وربط الأدلة" if is_ar else "Study narratives and evidence links"
            additional_report_tables[study_summary_title] = build_study_section_summary_rows(
                study_evaluation, is_ar=is_ar
            )
            additional_report_tables[study_detail_title] = build_study_section_detail_rows(
                study_evaluation, is_ar=is_ar
            )
            if study_evaluation["overall_status"] == "evidence_linked_review_required":
                section_status_label = (
                    "كل الأقسام مرتبطة بأدلة؛ تتطلب مراجعة بشرية"
                    if is_ar else "All sections are evidence-linked; human review required"
                )
            else:
                section_status_label = (
                    "توجد أقسام أو محاور تحتاج استكمالاً أو أدلة"
                    if is_ar else "Sections/topics still need content or evidence"
                )
            report_summary.update({
                ("حالة أقسام الدراسة" if is_ar else "Study-section status"): section_status_label,
            })
        except (ValueError, TypeError, json.JSONDecodeError) as study_error:
            report_summary.update({
                ("حالة أقسام الدراسة" if is_ar else "Study-section status"): (
                    "لم يتم التقييم: راجع محتوى الأقسام والأدلة" if is_ar else
                    "Not evaluated: review section/evidence input"
                ),
            })
            additional_report_tables[
                "تنبيه أقسام الدراسة" if is_ar else "Study section notice"
            ] = [{
                ("التفاصيل" if is_ar else "Details"): str(study_error)
            }]

        interpretation_title = "قراءة المؤشرات وحدودها" if is_ar else "Indicator interpretation and boundaries"
        additional_report_tables[interpretation_title] = build_financial_interpretation_rows(
            adv_npv,
            discount_rate_pct / 100,
            irr=adv_irr,
            payback_years=adv_payback,
            minimum_dscr=(
                financing_result["minimum_dscr"]
                if financing_result is not None else None
            ),
            is_ar=is_ar,
        )
        limitations_title = "نطاق النموذج والقيود" if is_ar else "Model scope and limitations"
        additional_report_tables[limitations_title] = (
            [
                {"البند": "نطاق الدراسة", "التوضيح": "هذا التصدير يغطي التقييم المالي الأولي؛ لا يغني عن دراسة سوق وفحص فني وتشغيلي وقانوني وتنظيمي موثق."},
                {"البند": "وحدة التصنيع", "التوضيح": "نموذج التصنيع قسم توضيحي مستقل بمدخلاته الافتراضية/المدخلة؛ لا يُدمج تلقائياً في صافي القيمة الحالية الأساسي."},
                {"البند": "الضرائب", "التوضيح": "نموذج مبسط وليس تشريعاً ضريبياً لدولة بعينها؛ لا يرحّل الخسائر الضريبية."},
                {"البند": "الاسترداد", "التوضيح": "فترة الاسترداد المعروضة بسيطة وغير مخصومة."},
                {"البند": "احتمالات المخاطر", "التوضيح": "احتمالات السيناريوهات مدخلات المستخدم وليست توقعات إحصائية."},
                {"البند": "مصادر البيانات", "التوضيح": "تسجيل المصدر لا يعني التحقق المستقل من دقته أو ترخيص إعادة استخدامه."},
                {"البند": "الاعتماد", "التوضيح": "النتائج لا تمثل موافقة تمويلية أو اعتماداً بنكياً أو رأياً قانونياً."},
            ]
            if is_ar else
            [
                {"Item": "Study scope", "Limitation": "This export covers preliminary financial assessment; it does not replace documented market, technical, operational, legal, or regulatory studies."},
                {"Item": "Manufacturing module", "Limitation": "The manufacturing model is a standalone illustrative module using entered/default inputs; it is not automatically reconciled into core NPV."},
                {"Item": "Tax", "Limitation": "Simplified model, not jurisdiction-specific tax law; tax losses are not carried forward."},
                {"Item": "Payback", "Limitation": "Displayed payback is simple and undiscounted."},
                {"Item": "Risk probabilities", "Limitation": "Scenario probabilities are user inputs, not statistical forecasts."},
                {"Item": "Data sources", "Limitation": "Registering a source does not independently verify accuracy or commercial reuse rights."},
                {"Item": "Reliance", "Limitation": "Outputs are not financing approval, bank certification, or legal advice."},
            ]
        )

        # Keep user-entered assumptions separate from calculated outputs and
        # sourced evidence in the customer-facing report.
        report_assumptions = {
            ("مدة المشروع" if is_ar else "Project life"): f"{int(project_years)} " + ("سنوات" if is_ar else "years"),
            ("الاستثمار المبدئي" if is_ar else "Initial investment"): fmt_money(initial_investment, currency),
            ("إيرادات السنة الأولى" if is_ar else "Year 1 revenue"): fmt_money(adv_revenue, currency),
            ("تكاليف التشغيل للسنة الأولى" if is_ar else "Year 1 operating costs"): fmt_money(adv_costs, currency),
            ("نمو الإيرادات السنوي" if is_ar else "Annual revenue growth"): f"{adv_growth_pct:.2f}%",
            ("نمو تكاليف التشغيل السنوي" if is_ar else "Annual operating cost growth"): f"{adv_cost_growth_pct:.2f}%",
            ("رأس المال العامل كنسبة من الإيرادات" if is_ar else "Working capital as % of revenue"): f"{adv_wc_pct:.2f}%",
            ("معدل الضريبة المفترض" if is_ar else "Assumed tax rate"): f"{adv_tax_pct:.2f}%",
            ("القيمة التخريدية" if is_ar else "Salvage value"): fmt_money(adv_salvage, currency),
            ("معدل الخصم" if is_ar else "Discount rate"): f"{discount_rate_pct:.2f}%",
            ("وحدة التصنيع التوضيحية — الطاقة السنوية" if is_ar else "Illustrative manufacturing module — annual capacity"): st.session_state.get("mfg_capacity", 10000.0),
            ("وحدة التصنيع التوضيحية — استغلال الطاقة" if is_ar else "Illustrative manufacturing module — utilization"): f'{st.session_state.get("mfg_utilization", 75.0):.2f}%',
            ("وحدة التصنيع التوضيحية — سعر بيع الوحدة" if is_ar else "Illustrative manufacturing module — unit selling price"): fmt_money(st.session_state.get("mfg_price", 100.0), currency),
            ("وحدة التصنيع التوضيحية — التكلفة المتغيرة للوحدة" if is_ar else "Illustrative manufacturing module — unit variable cost"): fmt_money(st.session_state.get("mfg_variable_cost", 60.0), currency),
            ("وحدة التصنيع التوضيحية — التكاليف الثابتة السنوية" if is_ar else "Illustrative manufacturing module — annual fixed costs"): fmt_money(st.session_state.get("mfg_fixed_costs", 200000.0), currency),
        }
        if loan_principal > 0:
            report_assumptions.update({
                ("أصل القرض" if is_ar else "Loan principal"): fmt_money(loan_principal, currency),
                ("معدل فائدة القرض السنوي" if is_ar else "Annual loan interest rate"): f"{loan_rate_pct:.2f}%",
                ("مدة القرض" if is_ar else "Loan term"): f"{int(loan_term)} " + ("سنوات" if is_ar else "years"),
            })
        if risk_result is not None:
            for scenario_key in ("optimistic", "base", "pessimistic"):
                report_assumptions[
                    (f"احتمال السيناريو {scenario_names[scenario_key]}" if is_ar
                     else f"{scenario_names[scenario_key]} scenario probability")
                ] = f"{probability_values[scenario_key]:.0f}%"
        assumptions_title = "سجل الافتراضات والمدخلات" if is_ar else "Assumptions and user inputs"
        additional_report_tables[assumptions_title] = build_assumption_register_rows(
            report_assumptions, is_ar=is_ar
        )
        if risk_result is not None:
            risk_title = "تحليل المخاطر المرجح" if is_ar else "Probability-weighted risk analysis"
            additional_report_tables[risk_title] = [
                {
                    ("السيناريو" if is_ar else "Scenario"): row["name"],
                    ("الاحتمال" if is_ar else "Probability"): f'{row["probability"]:.0%}',
                    ("صافي القيمة الحالية" if is_ar else "Net present value"): row["npv"],
                }
                for row in risk_result["scenarios"]
            ]

        # Carry decision-readiness into exports without presenting it as approval.
        report_review_checks = {
            key: bool(st.session_state.get(f"decision_check_{key}", False))
            for key in REQUIRED_REVIEW_CHECKS
        }
        try:
            report_evidence = json.loads(
                st.session_state.get("decision_evidence_json", "[]")
            )
            report_readiness = evaluate_decision_readiness(
                report_review_checks, report_evidence
            )
            readiness_status = {
                "insufficient_evidence": "أدلة غير كافية للمراجعة" if is_ar else "Insufficient evidence",
                "conditional": "جاهز بشروط واستكمالات" if is_ar else "Conditional — follow-up required",
                "ready_for_human_review": "جاهز للعرض على المراجعة البشرية فقط" if is_ar else "Ready for human review only",
            }[report_readiness["status"]]
            report_summary.update({
                ("حالة جاهزية الملف" if is_ar else "Decision-file readiness"): readiness_status,
                ("الأدلة المصدرية الحديثة" if is_ar else "Current sourced evidence"): report_readiness["evidence_coverage"]["current_sourced"],
                ("الأدلة المصدرية القديمة" if is_ar else "Stale sourced evidence"): report_readiness["evidence_coverage"]["stale_sourced"],
            })
            readiness_title = "مراجعة جاهزية القرار" if is_ar else "Decision-readiness review"
            additional_report_tables[readiness_title] = [
                {
                    ("بند المراجعة" if is_ar else "Review item"): (
                        ("تمت المراجعة" if report_review_checks[key] else "لم تتم الإشارة للمراجعة")
                        if is_ar else
                        ("Reviewed" if report_review_checks[key] else "Not attested")
                    ),
                    ("المفتاح" if is_ar else "Check"): key,
                }
                for key in REQUIRED_REVIEW_CHECKS
            ]
            evidence_register_rows = build_evidence_register_rows(
                report_evidence, is_ar=is_ar, max_records=25
            )
            if evidence_register_rows:
                evidence_register_title = (
                    "سجل الأدلة ومصادر البيانات" if is_ar else
                    "Evidence and source register"
                )
                additional_report_tables[evidence_register_title] = evidence_register_rows
        except (ValueError, TypeError, json.JSONDecodeError):
            report_summary.update({
                ("حالة جاهزية الملف" if is_ar else "Decision-file readiness"): (
                    "تعذر التقييم: بيانات الأدلة غير صالحة" if is_ar else
                    "Not evaluated: invalid evidence input"
                ),
            })
        if financing_result is not None:
            finance_report_title = "التدفقات النقدية للمستثمر وتغطية الدين" if is_ar else "Equity cash flows and debt coverage"
            additional_report_tables[finance_report_title] = [
                {
                    ("السنة" if is_ar else "Year"): row["year"],
                    ("تدفق المشروع" if is_ar else "Project cash flow"): row["project_cash_flow"],
                    ("النقد المتاح لخدمة الدين CFADS" if is_ar else "Cash flow available for debt service (CFADS)"): row["cfads"],
                    ("إنفاق صيانة رأسمالي" if is_ar else "Maintenance capital expenditure"): (maintenance_capex_by_year[row["year"] - 1] if row["year"] <= len(maintenance_capex_by_year) else None),
                    ("أصل الدين" if is_ar else "Principal"): row["principal"],
                    ("الفائدة" if is_ar else "Interest"): row["interest"],
                    ("خدمة الدين" if is_ar else "Debt service"): row["debt_service"],
                    ("DSCR" if is_ar else "DSCR"): f"{row['dscr']:.2f}x" if row["dscr"] is not None else "N/A",
                    ("تدفق المستثمر" if is_ar else "Equity cash flow"): row["equity_cash_flow"],
                }
                for row in financing_result["annual_rows"]
            ]
            maintenance_title = "جدول الإنفاق الرأسمالي للصيانة" if is_ar else "Maintenance capital expenditure schedule"
            additional_report_tables[maintenance_title] = [
                {
                    ("السنة" if is_ar else "Year"): year,
                    ("إنفاق الصيانة الرأسمالي" if is_ar else "Maintenance capital expenditure"): amount,
                }
                for year, amount in enumerate(maintenance_capex_by_year, start=1)
            ]

        # If the user has configured the monthly tab, include its exact
        # month-by-month schedule in both downloadable report formats.
        if "mcf_months" in st.session_state:
            try:
                report_months = int(st.session_state.get("mcf_months", 12))
                report_schedule_mode = st.session_state.get("mcf_schedule_mode", 0)
                if report_schedule_mode == 0:
                    report_monthly_revenues = [
                        st.session_state.get("mcf_revenue", monthly_revenue)
                    ] * report_months
                    report_monthly_costs = [
                        st.session_state.get("mcf_costs", monthly_costs)
                    ] * report_months
                else:
                    revenue_text = st.session_state.get(
                        "mcf_revenue_series",
                        ", ".join([str(float(monthly_revenue))] * report_months),
                    )
                    cost_text = st.session_state.get(
                        "mcf_cost_series",
                        ", ".join([str(float(monthly_costs))] * report_months),
                    )
                    report_monthly_revenues = parse_monthly_series(
                        "monthly_revenues", revenue_text, report_months
                    )
                    report_monthly_costs = parse_monthly_series(
                        "monthly_costs", cost_text, report_months
                    )

                report_wc_method = st.session_state.get("mcf_wc_method", 0)
                if report_wc_method == 0:
                    report_wc_pct = st.session_state.get("mcf_wc", 10.0) / 100
                    report_receivables_days = 0.0
                    report_inventory_days = 0.0
                    report_payable_days = 0.0
                else:
                    report_wc_pct = 0.0
                    report_receivables_days = st.session_state.get("mcf_receivables_days", 30.0)
                    report_inventory_days = st.session_state.get("mcf_inventory_days", 30.0)
                    report_payable_days = st.session_state.get("mcf_payable_days", 15.0)

                monthly_report = build_monthly_project_cash_flows(
                    initial_investment,
                    report_monthly_revenues,
                    report_monthly_costs,
                    working_capital_pct_revenue=report_wc_pct,
                    receivables_days=report_receivables_days,
                    inventory_days=report_inventory_days,
                    payable_days=report_payable_days,
                )
                monthly_title = "التدفقات النقدية الشهرية" if is_ar else "Monthly cash-flow schedule"
                monthly_rows = [
                    {
                        ("الشهر" if is_ar else "Month"): row["month"],
                        ("الإيرادات" if is_ar else "Revenue"): fmt_money(row["revenue"], currency),
                        ("التكاليف التشغيلية" if is_ar else "Operating costs"): fmt_money(row["operating_costs"], currency),
                        ("رأس المال العامل" if is_ar else "Working capital"): fmt_money(row["working_capital"], currency),
                        ("التدفق النقدي الحر" if is_ar else "Free cash flow"): fmt_money(row["free_cash_flow"], currency),
                    }
                    for row in monthly_report["monthly_rows"]
                ]
                additional_report_tables[monthly_title] = monthly_rows
            except (ValueError, TypeError) as monthly_report_error:
                st.warning(
                    f"لم يُدرج جدول التدفقات الشهرية في التقرير: {monthly_report_error}"
                    if is_ar else
                    f"The monthly schedule was omitted from the report: {monthly_report_error}"
                )

        st.markdown("### تنزيل التقارير" if is_ar else "### Download reports")
        pdf_col, excel_col = st.columns(2)
        with pdf_col:
            try:
                pdf_bytes = build_pdf_report(
                    project_name, currency, report_summary,
                    advanced_result["annual_rows"], loan_rows, is_ar=is_ar,
                    additional_tables=additional_report_tables,
                    report_metadata={
                        ("حالة الوثيقة" if is_ar else "Document status"): ("مسودة أولية" if is_ar else "Preliminary draft"),
                        ("إصدار التقرير" if is_ar else "Report version"): "1.1",
                    },
                )
                st.download_button(
                    "تنزيل تقرير PDF" if is_ar else "Download PDF report",
                    data=pdf_bytes,
                    file_name="feasibility_report.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            except Exception as exc:
                st.error(
                    f"تعذر إنشاء تقرير PDF: {exc}" if is_ar else
                    f"Could not generate PDF report: {exc}"
                )
        with excel_col:
            try:
                excel_bytes = build_excel_report(
                    project_name, currency, report_summary,
                    advanced_result["annual_rows"], loan_rows,
                    additional_tables=additional_report_tables,
                    report_metadata={
                        ("حالة الوثيقة" if is_ar else "Document status"): ("مسودة أولية" if is_ar else "Preliminary draft"),
                        ("إصدار التقرير" if is_ar else "Report version"): "1.1",
                    },
                    is_ar=is_ar,
                )
                st.download_button(
                    "تنزيل ملف Excel" if is_ar else "Download Excel workbook",
                    data=excel_bytes,
                    file_name="feasibility_report.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )
            except Exception as exc:
                st.error(
                    f"تعذر إنشاء ملف Excel: {exc}" if is_ar else
                    f"Could not generate Excel workbook: {exc}"
                )


with tabs[5]:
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

with tabs[6]:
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

with tabs[7]:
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


with tabs[8]:
    st.subheader("نموذج اقتصاديات المزرعة متعددة المحاصيل" if is_ar else "Multi-crop farm economics")
    st.caption(
        "أدخل خطة مستقلة لكل محصول. الدورات السنوية تزيد الإنتاج والتكاليف المتغيرة ولا تضاعف مساحة الأرض."
        if is_ar else
        "Enter a separate plan for each crop. Annual cycles increase output and variable costs, not physical land area."
    )
    crop_count = int(st.number_input(
        "عدد المحاصيل" if is_ar else "Number of crops",
        min_value=1, max_value=12, value=2, step=1, key="mc_crop_count",
    ))
    available_land = st.number_input(
        "المساحة الكلية المتاحة (هكتار)" if is_ar else "Total available land (hectares)",
        min_value=0.0, value=100.0, step=5.0, key="mc_available_land",
        help="اجعلها صفراً لتعطيل قيد المساحة." if is_ar else "Set to zero to disable the available-land constraint.",
    )
    shared_fixed_costs = st.number_input(
        "التكاليف الثابتة السنوية المشتركة للمزرعة" if is_ar else "Annual shared farm fixed costs",
        min_value=0.0, value=20000.0, step=1000.0, key="mc_shared_fixed",
    )
    crop_plans = []
    for crop_index in range(crop_count):
        with st.expander(
            (f"المحصول {crop_index + 1}" if is_ar else f"Crop {crop_index + 1}"),
            expanded=crop_index < 2,
        ):
            name_col, area_col, yield_col = st.columns(3)
            with name_col:
                crop_name = st.text_input(
                    "اسم المحصول" if is_ar else "Crop name",
                    value=("قمح" if is_ar else "Wheat") if crop_index == 0 else (f"محصول {crop_index + 1}" if is_ar else f"Crop {crop_index + 1}"),
                    key=f"mc_name_{crop_index}",
                )
            with area_col:
                crop_area = st.number_input(
                    "المساحة (هكتار)" if is_ar else "Area (hectares)",
                    min_value=0.0, value=10.0, step=1.0, key=f"mc_area_{crop_index}",
                )
            with yield_col:
                crop_yield = st.number_input(
                    "الإنتاجية (طن/هكتار/دورة)" if is_ar else "Yield (tonnes/hectare/cycle)",
                    min_value=0.0, value=3.0, step=0.25, key=f"mc_yield_{crop_index}",
                )
            cycles_col, price_col, cost_col = st.columns(3)
            with cycles_col:
                crop_cycles = st.number_input(
                    "الدورات سنوياً" if is_ar else "Cycles per year",
                    min_value=1, max_value=12, value=1, step=1, key=f"mc_cycles_{crop_index}",
                )
            with price_col:
                crop_price = st.number_input(
                    "سعر بيع الطن" if is_ar else "Selling price per tonne",
                    min_value=0.0, value=1200.0, step=50.0, key=f"mc_price_{crop_index}",
                )
            with cost_col:
                crop_variable_cost = st.number_input(
                    "التكلفة المتغيرة للهكتار/الدورة" if is_ar else "Variable cost per hectare/cycle",
                    min_value=0.0, value=650.0, step=25.0, key=f"mc_variable_{crop_index}",
                )
            crop_plans.append({
                "crop_name": crop_name,
                "cultivated_area_hectares": crop_area,
                "yield_tonnes_per_hectare_per_cycle": crop_yield,
                "crop_cycles_per_year": int(crop_cycles),
                "selling_price_per_tonne": crop_price,
                "variable_costs_per_hectare_per_cycle": {"other": crop_variable_cost},
            })
    try:
        multi_crop = calculate_multi_crop_economics(
            crop_plans,
            annual_shared_fixed_costs=shared_fixed_costs,
            available_land_hectares=available_land if available_land > 0 else None,
        )
        mc_metrics = st.columns(3)
        mc_metrics[0].metric(
            "الإنتاج السنوي (طن)" if is_ar else "Annual production (tonnes)",
            f"{multi_crop['annual_production_tonnes']:,.2f}",
        )
        mc_metrics[1].metric(
            "الإيرادات السنوية" if is_ar else "Annual revenue",
            fmt_money(multi_crop["annual_revenue"], currency),
        )
        mc_metrics[2].metric(
            "التكاليف التشغيلية السنوية" if is_ar else "Annual operating costs",
            fmt_money(multi_crop["total_operating_costs"], currency),
        )
        mc_metrics2 = st.columns(3)
        mc_metrics2[0].metric(
            "الربح التشغيلي السنوي" if is_ar else "Annual operating profit",
            fmt_money(multi_crop["annual_operating_profit"], currency),
        )
        mc_metrics2[1].metric(
            "هامش المساهمة (%)" if is_ar else "Contribution margin ratio",
            f"{multi_crop['contribution_margin_ratio']:.2%}" if multi_crop["contribution_margin_ratio"] is not None else "N/A",
        )
        mc_metrics2[2].metric(
            "نقطة التعادل للإيرادات" if is_ar else "Break-even revenue",
            fmt_money(multi_crop["break_even_revenue"], currency) if multi_crop["break_even_revenue"] is not None else ("غير متاح" if is_ar else "N/A"),
        )
        if multi_crop["land_utilization_rate"] is not None:
            st.metric(
                "نسبة استغلال الأرض" if is_ar else "Land utilization",
                f"{multi_crop['land_utilization_rate']:.1%}",
                help=f"{multi_crop['remaining_land_hectares']:,.2f} " + ("هكتار متبقٍ" if is_ar else "hectares remaining"),
            )
        crop_labels = {
            "crop_name": "المحصول" if is_ar else "Crop",
            "cultivated_area_hectares": "المساحة (هكتار)" if is_ar else "Area (ha)",
            "crop_cycles_per_year": "الدورات" if is_ar else "Cycles",
            "annual_production_tonnes": "الإنتاج السنوي (طن)" if is_ar else "Annual production (t)",
            "selling_price_per_tonne": "سعر الطن" if is_ar else "Price/tonne",
            "annual_revenue": "الإيرادات" if is_ar else "Revenue",
            "annual_variable_costs": "التكاليف المتغيرة" if is_ar else "Variable costs",
            "contribution_margin": "هامش المساهمة" if is_ar else "Contribution margin",
            "variable_cost_break_even_price_per_tonne": "سعر التعادل المتغير/طن" if is_ar else "Variable-cost break-even price/t",
        }
        st.dataframe(
            [{crop_labels[key]: row[key] for key in crop_labels} for row in multi_crop["crop_rows"]],
            use_container_width=True, hide_index=True,
        )
        st.caption(
            "التكلفة المتغيرة المدخلة لكل محصول هي إجمالي التكلفة المتغيرة للهكتار في الدورة، وليست تفصيلاً لبنود التكلفة. التكاليف الثابتة المشتركة تُحسب مرة واحدة على مستوى المزرعة. سعر التعادل لكل محصول لا يشمل التكاليف الثابتة المشتركة."
            if is_ar else
            "The variable-cost input is the total variable cost per hectare per cycle, not a detailed cost breakdown. Shared fixed costs are counted once at farm level. Crop-level break-even prices exclude shared fixed costs."
        )
        report_summary = {
            ("عدد المحاصيل" if is_ar else "Crop count"): multi_crop["crop_count"],
            ("المساحة المزروعة (هكتار)" if is_ar else "Cultivated area (ha)"): multi_crop["cultivated_area_hectares"],
            ("الإنتاج السنوي (طن)" if is_ar else "Annual production (tonnes)"): multi_crop["annual_production_tonnes"],
            ("الإيرادات السنوية" if is_ar else "Annual revenue"): multi_crop["annual_revenue"],
            ("التكاليف المتغيرة" if is_ar else "Variable costs"): multi_crop["annual_variable_costs"],
            ("التكاليف الثابتة المشتركة" if is_ar else "Shared fixed costs"): multi_crop["annual_shared_fixed_costs"],
            ("إجمالي التكاليف التشغيلية" if is_ar else "Total operating costs"): multi_crop["total_operating_costs"],
            ("الربح التشغيلي السنوي" if is_ar else "Annual operating profit"): multi_crop["annual_operating_profit"],
            ("نسبة هامش المساهمة" if is_ar else "Contribution margin ratio"): (
                f"{multi_crop['contribution_margin_ratio']:.2%}"
                if multi_crop["contribution_margin_ratio"] is not None else "N/A"
            ),
            ("نقطة التعادل للإيرادات" if is_ar else "Break-even revenue"): (
                multi_crop["break_even_revenue"]
                if multi_crop["break_even_revenue"] is not None else "N/A"
            ),
        }
        crop_report_rows = [{
            ("المحصول" if is_ar else "Crop"): row["crop_name"],
            ("المساحة (هكتار)" if is_ar else "Area (ha)"): row["cultivated_area_hectares"],
            ("الدورات سنوياً" if is_ar else "Cycles/year"): row["crop_cycles_per_year"],
            ("الإنتاج السنوي (طن)" if is_ar else "Annual production (t)"): row["annual_production_tonnes"],
            ("سعر الطن" if is_ar else "Price/tonne"): row["selling_price_per_tonne"],
            ("الإيرادات" if is_ar else "Revenue"): row["annual_revenue"],
            ("التكاليف المتغيرة" if is_ar else "Variable costs"): row["annual_variable_costs"],
            ("هامش المساهمة" if is_ar else "Contribution margin"): row["contribution_margin"],
        } for row in multi_crop["crop_rows"]]
        report_name = st.session_state.get("report_project_name", "مشروعي" if is_ar else "My project")
        report_col1, report_col2 = st.columns(2)
        with report_col1:
            try:
                pdf_bytes = build_pdf_report(
                    report_name, currency, report_summary, [],
                    is_ar=is_ar,
                    additional_tables={("اقتصاديات المحاصيل" if is_ar else "Crop economics"): crop_report_rows},
                    report_metadata={
                        ("حالة الوثيقة" if is_ar else "Document status"): ("مسودة أولية" if is_ar else "Preliminary draft"),
                        ("إصدار التقرير" if is_ar else "Report version"): "1.1",
                    },
                )
                st.download_button(
                    "تنزيل تقرير PDF" if is_ar else "Download PDF report",
                    data=pdf_bytes, file_name="multi_crop_feasibility_report.pdf",
                    mime="application/pdf", key="mc_pdf_report", use_container_width=True,
                )
            except Exception as exc:
                st.error(
                    f"تعذر إنشاء تقرير PDF للمحاصيل: {exc}" if is_ar else
                    f"Could not generate the crop PDF report: {exc}"
                )
        with report_col2:
            try:
                excel_bytes = build_excel_report(
                    report_name, currency, report_summary, [],
                    additional_tables={("اقتصاديات المحاصيل" if is_ar else "Crop economics"): crop_report_rows},
                    report_metadata={
                        ("حالة الوثيقة" if is_ar else "Document status"): ("مسودة أولية" if is_ar else "Preliminary draft"),
                        ("إصدار التقرير" if is_ar else "Report version"): "1.1",
                    },
                    is_ar=is_ar,
                )
                st.download_button(
                    "تنزيل تقرير Excel" if is_ar else "Download Excel report",
                    data=excel_bytes, file_name="multi_crop_feasibility_report.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="mc_excel_report", use_container_width=True,
                )
            except Exception as exc:
                st.error(
                    f"تعذر إنشاء ملف Excel للمحاصيل: {exc}" if is_ar else
                    f"Could not generate the crop Excel workbook: {exc}"
                )
    except (ValueError, RuntimeError) as exc:
        st.error(
            f"تعذر حساب النموذج أو إنشاء التقرير: {exc}" if is_ar else
            f"Could not calculate the model or generate its report: {exc}"
        )
    st.warning(
        "هذا نموذج تشغيلي سنوي أولي، ولا يستنتج توافق الدورة الزراعية أو مواعيد الزراعة أو المياه أو التربة أو تفاعل الغلة أو التخزين أو الفاقد أو موسمية الأسعار أو الضرائب أو التمويل أو الإنفاق الرأسمالي."
        if is_ar else
        "This is an annual operating model. It does not infer crop rotation, planting calendars, water, soil, yield interactions, storage, post-harvest losses, price seasonality, taxes, financing, or capital expenditure."
    )

with tabs[9]:
    st.subheader("مصادر البيانات والأدلة" if is_ar else "Data sources and evidence")
    st.caption(
        "كتالوج أولي لمصادر مؤسسية رسمية. وجود المصدر لا يعني أن بياناته جرى استيرادها أو التحقق من صلاحية استخدامها التجاري."
        if is_ar else
        "An initial catalog of official institutional sources. Listing a source does not mean its datasets have been ingested or cleared for commercial reuse."
    )
    try:
        source_registry = load_source_registry()
        readiness = {
            item["source_id"]: item
            for item in ingestion_readiness_report(source_registry)
        }
        countries = ["الكل", "مصر", "السعودية"] if is_ar else ["All", "Egypt", "Saudi Arabia"]
        country_choice = st.selectbox(
            "الدولة" if is_ar else "Country",
            countries,
            key="source_country_filter",
        )
        country_code = (
            None if country_choice in {"الكل", "All"}
            else ("EG" if country_choice in {"مصر", "Egypt"} else "SA")
        )
        all_topics = sorted({
            topic
            for source in source_registry["sources"]
            for topic in source["topics"]
        })
        topic_choice = st.selectbox(
            "مجال البيانات" if is_ar else "Data topic",
            (["كل المجالات"] if is_ar else ["All topics"]) + all_topics,
            key="source_topic_filter",
        )
        topic_filter = None if topic_choice in {"كل المجالات", "All topics"} else topic_choice
        visible_sources = find_sources(
            source_registry,
            country=country_code,
            topic=topic_filter,
        )
        ready_count = sum(
            1 for source in visible_sources
            if readiness[source["source_id"]]["eligible"]
        )
        summary_cols = st.columns(3)
        summary_cols[0].metric(
            "المصادر المعروضة" if is_ar else "Sources shown",
            len(visible_sources),
        )
        summary_cols[1].metric(
            "جاهز للاستيراد" if is_ar else "Ingestion-ready",
            ready_count,
        )
        summary_cols[2].metric(
            "يحتاج تحققاً إضافياً" if is_ar else "Needs further verification",
            len(visible_sources) - ready_count,
        )
        rows = []
        for source in visible_sources:
            status = readiness[source["source_id"]]
            rows.append({
                ("المؤسسة" if is_ar else "Institution"): source["institution"],
                ("الدولة" if is_ar else "Country"): source["country"],
                ("الموضوعات" if is_ar else "Topics"): ", ".join(source["topics"]),
                ("حالة الوصول" if is_ar else "Access status"): source["endpoint_status"],
                ("حالة الترخيص" if is_ar else "License status"): source["license_status"],
                ("جاهزية الاستيراد" if is_ar else "Ingestion eligible"): (
                    "نعم" if status["eligible"] else "لا"
                ) if is_ar else ("Yes" if status["eligible"] else "No"),
                ("رابط المصدر" if is_ar else "Source URL"): source["landing_page"],
            })
        st.dataframe(rows, use_container_width=True, hide_index=True)
        for source in visible_sources:
            with st.expander(source["institution"]):
                st.markdown(f"[{source['landing_page']}]({source['landing_page']})")
                st.write(
                    ("تاريخ آخر مراجعة للسجل: " if is_ar else "Registry last reviewed: ")
                    + source["last_verified_on"]
                )
                st.write(source["verification_note"])
                gate = readiness[source["source_id"]]
                if gate["eligible"]:
                    st.success("اجتاز بوابتي الوصول والترخيص." if is_ar else "Passed access and license gates.")
                else:
                    st.warning(
                        "لم يُعتمد للاستيراد بعد: " + "، ".join(gate["reasons"])
                        if is_ar else
                        "Not approved for ingestion yet: " + ", ".join(gate["reasons"])
                    )
        st.info(
            "لا توجد حتى الآن موصلات تجلب بيانات مباشرة من هذه الجهات. لا تستخدم أي رقم من هذا الكتالوج كمدخل سوقي؛ أدخل بيانات المشروع بعد التحقق من مصدرها وتاريخها ووحدتها."
            if is_ar else
            "No live data connectors are active yet. Do not use this catalog itself as market data; enter project figures only after verifying their source, date, and unit."
        )
    except (ValueError, OSError) as exc:
        st.error(
            f"تعذر تحميل سجل المصادر: {exc}" if is_ar else
            f"Could not load the source registry: {exc}"
        )

with tabs[10]:
    st.subheader("جاهزية ملف القرار الاستثماري" if is_ar else "Investment decision-file readiness")
    st.caption(
        "قائمة تحقق شفافة لتنظيم الملف قبل عرضه على مختص. لا تمثل موافقة استثمارية أو ضماناً للجدوى."
        if is_ar else
        "A transparent checklist to organize the file before qualified review. It is not investment approval or a feasibility guarantee."
    )
    check_labels = {
        "project_inputs_reviewed": ("تمت مراجعة مدخلات المشروع" if is_ar else "Project inputs reviewed"),
        "market_evidence_reviewed": ("تمت مراجعة أدلة السوق" if is_ar else "Market evidence reviewed"),
        "regulatory_assumptions_reviewed": ("تمت مراجعة الافتراضات التنظيمية" if is_ar else "Regulatory assumptions reviewed"),
        "downside_scenarios_reviewed": ("تمت مراجعة سيناريوهات الهبوط" if is_ar else "Downside scenarios reviewed"),
        "implementation_plan_reviewed": ("تمت مراجعة خطة التنفيذ" if is_ar else "Implementation plan reviewed"),
    }
    review_checks = {}
    review_columns = st.columns(2)
    for index, key in enumerate(REQUIRED_REVIEW_CHECKS):
        with review_columns[index % 2]:
            review_checks[key] = st.checkbox(
                check_labels[key],
                value=False,
                key=f"decision_check_{key}",
            )
    st.caption(
        "هذه الإشارات إقرارات من المستخدم وليست تحققاً آلياً من حدوث المراجعة أو جودتها."
        if is_ar else
        "These are user attestations, not automated verification that the reviews occurred or were adequate."
    )
    # Guided evidence entry keeps structured provenance accessible to non-technical users.
    st.session_state.setdefault("decision_evidence_json", "[]")
    try:
        existing_evidence = json.loads(st.session_state["decision_evidence_json"])
        evidence_count = len(existing_evidence) if isinstance(existing_evidence, list) else 0
        existing_evidence_ids = {
            item.get("record_id") for item in existing_evidence
            if isinstance(item, dict) and isinstance(item.get("record_id"), str)
        }
    except (ValueError, TypeError, json.JSONDecodeError):
        evidence_count = 0
        existing_evidence_ids = set()
    next_evidence_number = 1
    while f"EVID-{next_evidence_number:03d}" in existing_evidence_ids:
        next_evidence_number += 1
    suggested_evidence_id = f"EVID-{next_evidence_number:03d}"
    evidence_type_labels = {
        "verified_observation": "ملاحظة من مصدر — غير متحقق منها مستقلاً" if is_ar else "Source-reported observation — not independently verified",
        "source_estimate": "تقدير منشور من مصدر" if is_ar else "Published source estimate",
        "technical_reference": "مرجع فني/مواصفة أو مستند هندسي" if is_ar else "Technical reference / specification",
        "official_regulatory_reference": "مرجع قانوني/تنظيمي رسمي" if is_ar else "Official legal/regulatory reference",
        "user_input": "مدخل من العميل" if is_ar else "Client-provided input",
        "model_assumption": "افتراض في النموذج" if is_ar else "Model assumption",
        "ai_interpretation": "تفسير مولّد بالذكاء الاصطناعي" if is_ar else "AI interpretation",
    }
    with st.expander("إضافة دليل جديد" if is_ar else "Add an evidence record", expanded=True):
        try:
            evidence_source_registry = load_source_registry()
            selected_project_country = st.session_state.get("study_country_code", "EG")
            evidence_source_by_id = {
                item["source_id"]: item
                for item in evidence_source_registry["sources"]
                if item["country"] == selected_project_country
            }
            evidence_source_options = ["manual"] + sorted(evidence_source_by_id)
            if st.session_state.get("evidence_source_choice", "manual") not in evidence_source_options:
                st.session_state["evidence_source_choice"] = "manual"
                st.session_state["evidence_source_id"] = ""
                st.session_state["evidence_publisher"] = ""
                st.session_state["evidence_source_url"] = ""
                st.session_state["evidence_update_frequency"] = (
                    "غير محددة" if is_ar else "Unknown"
                )
                st.session_state["evidence_license_status"] = "not_reviewed"
            st.selectbox(
                "اختيار مصدر رسمي مسجل (اختياري)" if is_ar else "Choose a registered official source (optional)",
                options=evidence_source_options,
                format_func=lambda value: (
                    "إدخال يدوي" if is_ar else "Manual entry"
                ) if value == "manual" else (
                    f'{evidence_source_by_id[value]["institution"]} ({evidence_source_by_id[value]["country"]})'
                ),
                key="evidence_source_choice",
                on_change=prefill_evidence_source_fields,
            )
            chosen_source_id = st.session_state.get("evidence_source_choice", "manual")
            if chosen_source_id in evidence_source_by_id:
                chosen_source = evidence_source_by_id[chosen_source_id]
                chosen_url = chosen_source.get("data_page") or chosen_source["landing_page"]
                st.caption(
                    ("مصدر للاستكشاف فقط؛ لم يتم جلب البيانات أو التحقق من ترخيص إعادة الاستخدام. " if is_ar else "Discovery entry only; data has not been ingested and reuse terms are not verified. ")
                    + chosen_source["endpoint_status"] + " · " + chosen_source["license_status"]
                )
                st.markdown(
                    f'[فتح صفحة المصدر الرسمية]({chosen_url})'
                    if is_ar else f'[Open official source page]({chosen_url})'
                )
        except (ValueError, OSError):
            st.warning("تعذر تحميل دليل المصادر الرسمية." if is_ar else "Official source directory could not be loaded.")
        with st.form("guided_evidence_entry", clear_on_submit=False):
            evidence_type = st.selectbox(
                "نوع الدليل" if is_ar else "Evidence type",
                options=list(EVIDENCE_TYPES),
                format_func=lambda item: evidence_type_labels[item],
            )
            evidence_cols = st.columns(2)
            with evidence_cols[0]:
                evidence_id = st.text_input(
                    "معرّف السجل" if is_ar else "Record ID",
                    value=suggested_evidence_id,
                    key=f"evidence_id_{suggested_evidence_id}",
                )
                evidence_claim = st.text_input(
                    "ما المعلومة التي يدعمها الدليل؟" if is_ar else "What claim does this evidence support?",
                    placeholder="مثال: متوسط سعر البيع للوحدة" if is_ar else "e.g. Average selling price per unit",
                )
                evidence_value_text = st.text_input(
                    "القيمة" if is_ar else "Value",
                    placeholder="مثال: 1250" if is_ar else "e.g. 1250",
                )
                evidence_unit = st.text_input(
                    "الوحدة" if is_ar else "Unit",
                    placeholder="جنيه/وحدة" if is_ar else "EGP/unit",
                )
            with evidence_cols[1]:
                evidence_geography = st.text_input(
                    "النطاق الجغرافي" if is_ar else "Geography",
                    placeholder="مصر - القاهرة" if is_ar else "Egypt - Cairo",
                )
                evidence_confidence = st.slider(
                    "درجة الثقة التقديرية" if is_ar else "Estimated confidence",
                    min_value=0.0, max_value=1.0, value=0.7, step=0.05,
                    help="تقدير إدخال المستخدم، وليس درجة موثوقية محسوبة آلياً." if is_ar else "User-entered estimate, not an automatically calculated reliability score.",
                )
                evidence_methodology = st.text_input(
                    "المنهجية (اختياري)" if is_ar else "Methodology (optional)",
                )
            st.caption(
                "للدليل المنشور، أضف الناشر والرابط وتاريخ النشر ودورية التحديث وحالة الترخيص. لا يعني إدخال الرابط أن محتواه أو حقوق استخدامه قد تم التحقق منها."
                if is_ar else
                "For published evidence, provide publisher, URL, publication date, update frequency, and reuse-terms status. Entering a URL does not verify its contents or reuse rights."
            )
            source_cols = st.columns(2)
            with source_cols[0]:
                evidence_publisher = st.text_input("الجهة الناشرة" if is_ar else "Publisher", key="evidence_publisher")
                evidence_source_url = st.text_input("رابط المصدر" if is_ar else "Source URL", key="evidence_source_url")
            with source_cols[1]:
                evidence_publication_date = st.text_input(
                    "تاريخ النشر (YYYY-MM-DD)" if is_ar else "Publication date (YYYY-MM-DD)",
                    value=datetime.now(timezone.utc).date().isoformat(),
                )
                evidence_update_frequency = st.text_input(
                    "دورية تحديث البيانات (أو غير محددة)" if is_ar else "Dataset update frequency (or unknown)",
                    value="غير محددة" if is_ar else "Unknown",
                    key="evidence_update_frequency",
                )
                evidence_license_status = st.selectbox(
                    "حالة الترخيص/شروط الاستخدام" if is_ar else "License / reuse terms status",
                    options=["not_reviewed", "terms_review_required", "permission_required", "open_license_verified", "restricted"],
                    format_func=lambda value: {
                        "not_reviewed": "لم تراجع" if is_ar else "Not reviewed",
                        "terms_review_required": "تتطلب مراجعة الشروط" if is_ar else "Terms review required",
                        "permission_required": "يتطلب إذناً" if is_ar else "Permission required",
                        "open_license_verified": "ترخيص مفتوح تم التحقق منه" if is_ar else "Open license verified",
                        "restricted": "مقيد" if is_ar else "Restricted",
                    }[value],
                    key="evidence_license_status",
                )
                evidence_license_url = st.text_input(
                    "رابط شروط الاستخدام/الترخيص (اختياري)" if is_ar else "License / terms URL (optional)",
                    key="evidence_license_url",
                )
                evidence_notes = st.text_input("ملاحظات (اختياري)" if is_ar else "Notes (optional)")
            evidence_submitted = st.form_submit_button(
                "إضافة السجل والتحقق منه" if is_ar else "Add and validate record",
                use_container_width=True,
            )
        if evidence_submitted:
            try:
                existing_records = json.loads(st.session_state["decision_evidence_json"])
                if not isinstance(existing_records, list):
                    raise ValueError("يجب أن تكون سجلات الأدلة قائمة." if is_ar else "Evidence records must be a list.")
                evidence_value = evidence_value_text.strip()
                try:
                    normalized_value = float(evidence_value)
                except ValueError:
                    normalized_value = evidence_value
                new_record = {
                    "record_id": evidence_id.strip(),
                    "claim": evidence_claim.strip(),
                    "value": normalized_value,
                    "unit": evidence_unit.strip(),
                    "geography": evidence_geography.strip(),
                    "evidence_type": evidence_type,
                    "confidence": evidence_confidence,
                }
                if evidence_methodology.strip():
                    new_record["methodology"] = evidence_methodology.strip()
                if evidence_notes.strip():
                    new_record["notes"] = evidence_notes.strip()
                if evidence_type in SOURCED_TYPES:
                    selected_registry_id = st.session_state.get("evidence_source_id", "")
                    if selected_registry_id:
                        new_record["source_id"] = selected_registry_id
                    new_record.update({
                        "publisher": evidence_publisher.strip(),
                        "source_url": evidence_source_url.strip(),
                        "publication_date": evidence_publication_date.strip(),
                        "retrieved_at": datetime.now(timezone.utc).isoformat(),
                        "update_frequency": evidence_update_frequency.strip(),
                        "license_status": evidence_license_status,
                    })
                    if evidence_license_url.strip():
                        new_record["license_terms_url"] = evidence_license_url.strip()
                normalized_record = validate_evidence_record(new_record)
                existing_records.append(normalized_record)
                st.session_state["decision_evidence_json"] = json.dumps(
                    existing_records, ensure_ascii=False, indent=2
                )
                st.success("تمت إضافة الدليل والتحقق من بنيته." if is_ar else "Evidence record added and structurally validated.")
                st.rerun()
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                st.error(f"تعذر إضافة الدليل: {exc}" if is_ar else f"Evidence record could not be added: {exc}")

    with st.expander("عرض/تحرير سجلات JSON (للمستخدم المتقدم)" if is_ar else "View/edit evidence JSON (advanced)", expanded=False):
        st.text_area(
            "سجلات الأدلة" if is_ar else "Evidence records",
            height=180,
            key="decision_evidence_json",
            help="يمكنك مراجعة السجلات أو تعديلها مباشرة. ستتم إعادة التحقق منها عند تقييم الجاهزية." if is_ar else "Review or edit records directly. They are revalidated when readiness is evaluated.",
        )
    evidence_json = st.session_state["decision_evidence_json"]
    try:
        evidence_records = json.loads(evidence_json)
        readiness_result = evaluate_decision_readiness(
            review_checks, evidence_records
        )
        status_labels = {
            "insufficient_evidence": "أدلة غير كافية للمراجعة" if is_ar else "Insufficient evidence",
            "conditional": "جاهز بشروط واستكمالات" if is_ar else "Conditional — follow-up required",
            "ready_for_human_review": "جاهز للعرض على المراجعة البشرية" if is_ar else "Ready for human review",
        }
        status = readiness_result["status"]
        if status == "ready_for_human_review":
            st.success(status_labels[status])
        elif status == "conditional":
            st.warning(status_labels[status])
        else:
            st.error(status_labels[status])
        coverage = readiness_result["evidence_coverage"]
        evidence_cols = st.columns(4)
        evidence_cols[0].metric("إجمالي السجلات" if is_ar else "Total records", coverage["total"])
        evidence_cols[1].metric("أدلة مصدرية حديثة" if is_ar else "Current sourced records", coverage["current_sourced"])
        evidence_cols[2].metric("أدلة مصدرية قديمة" if is_ar else "Stale sourced records", coverage["stale_sourced"])
        evidence_cols[3].metric("جهات نشر مختلفة" if is_ar else "Distinct publishers", coverage["distinct_publishers"])
        if readiness_result["blockers"]:
            st.write("نقاط تحتاج معالجة:" if is_ar else "Items requiring attention:")
            st.write([
                check_labels.get(item, (
                    "لا توجد أدلة مصدرية حديثة" if is_ar else "No current sourced evidence"
                ))
                for item in readiness_result["blockers"]
            ])
        if readiness_result["stale_record_ids"]:
            st.warning(
                ("معرّفات السجلات القديمة: " if is_ar else "Stale record IDs: ")
                + ", ".join(readiness_result["stale_record_ids"])
            )
        st.info(
            "حتى عند ظهور حالة الجاهزية، فهذا يعني تنظيم الملف للمراجعة البشرية فقط. لا يثبت موثوقية المصدر أو كفاية الأدلة أو الامتثال أو صلاحية الاستثمار."
            if is_ar else
            "Even a ready status means only that the file is organized for human review. It does not certify source authority, evidence sufficiency, compliance, or investment merit."
        )
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        st.error(
            f"تعذر تقييم الجاهزية: {exc}" if is_ar else
            f"Readiness could not be evaluated: {exc}"
        )

with tabs[11]:
    st.subheader("أقسام دراسة الجدوى وربط الادعاءات بالأدلة" if is_ar else "Feasibility study sections and claim-level evidence")
    st.caption(
        "أدخل محتوى خاصاً بمشروعك لكل محور، ثم اربط كل ادعاء بمعرّف دليل مصدري أُضيف في تبويب جاهزية القرار. لا تُحتسب مدخلات العميل أو افتراضات النموذج كأدلة سوق/قانونية."
        if is_ar else
        "Enter project-specific analysis for each topic and link each claim to a sourced evidence-record ID added in Decision readiness. Client inputs and model assumptions do not count as market/legal evidence."
    )
    country_code = st.selectbox(
        "دولة المشروع" if is_ar else "Project country",
        options=["EG", "SA"],
        format_func=lambda value: ("مصر" if value == "EG" else "السعودية") if is_ar else ("Egypt" if value == "EG" else "Saudi Arabia"),
        key="study_country_code",
    )
    try:
        stored_sections = json.loads(st.session_state.get("study_sections_json", "{}"))
        if not isinstance(stored_sections, dict):
            stored_sections = {}
    except (ValueError, TypeError, json.JSONDecodeError):
        stored_sections = {}
    for section_id, definition in SECTION_DEFINITIONS.items():
        saved_section = stored_sections.get(section_id, {})
        saved_responses = saved_section.get("responses", {}) if isinstance(saved_section, dict) else {}
        saved_links = saved_section.get("evidence_by_field", {}) if isinstance(saved_section, dict) else {}
        with st.expander(
            definition["title_ar"] if is_ar else definition["title_en"],
            expanded=(section_id == "market"),
        ):
            st.markdown(
                "**مصادر رسمية مقترحة للاستكشاف**" if is_ar else "**Suggested official sources to explore**"
            )
            try:
                registry = load_source_registry()
                country_sources = find_sources(registry, country=country_code)
                relevant_topics = set(SECTION_SOURCE_TOPICS[section_id])
                suggested = {
                    source["source_id"]: source
                    for source in country_sources
                    if relevant_topics.intersection(source["topics"])
                }
                if suggested:
                    for source in suggested.values():
                        source_entry_url = source.get("data_page") or source["landing_page"]
                        st.markdown(
                            f'- [{source["institution"]}]({source_entry_url}) · '
                            f'{source["endpoint_status"]} · {source["license_status"]}'
                        )
                else:
                    st.caption("لا توجد جهة مسجلة لهذا الموضوع في الدولة المختارة؛ يلزم بحث مصدر رسمي مناسب." if is_ar else "No registered source is mapped to this topic for the selected country; identify an appropriate official source.")
            except (ValueError, OSError):
                st.warning("تعذر تحميل دليل المصادر الرسمي." if is_ar else "The official source directory could not be loaded.")
            for field_id, label_ar, label_en in definition["fields"]:
                response_key = f"study_{section_id}_{field_id}_response"
                evidence_key = f"study_{section_id}_{field_id}_evidence"
                if response_key not in st.session_state:
                    st.session_state[response_key] = saved_responses.get(field_id, "")
                if evidence_key not in st.session_state:
                    saved_ids = saved_links.get(field_id, [])
                    st.session_state[evidence_key] = ", ".join(saved_ids) if isinstance(saved_ids, list) else ""
                st.text_area(
                    label_ar if is_ar else label_en,
                    key=response_key,
                    height=85,
                    placeholder="أدخل نتائج التحليل، مع تحديد النطاق والفترة والوحدات عند الحاجة." if is_ar else "Enter project-specific findings, including geography, period, and units where relevant.",
                )
                st.text_input(
                    "معرّفات الأدلة المصدرية المرتبطة (افصل بينها بفواصل)" if is_ar else "Linked sourced evidence IDs (comma-separated)",
                    key=evidence_key,
                    placeholder="EVID-001, EVID-002",
                )

    sections_payload = {}
    for section_id, definition in SECTION_DEFINITIONS.items():
        responses = {}
        evidence_by_field = {}
        for field_id, _, _ in definition["fields"]:
            responses[field_id] = st.session_state.get(f"study_{section_id}_{field_id}_response", "")
            raw_ids = st.session_state.get(f"study_{section_id}_{field_id}_evidence", "")
            evidence_by_field[field_id] = [item.strip() for item in raw_ids.split(",") if item.strip()]
        sections_payload[section_id] = {
            "responses": responses,
            "evidence_by_field": evidence_by_field,
        }
    st.session_state["study_sections_json"] = json.dumps(sections_payload, ensure_ascii=False)
    try:
        current_evidence = json.loads(st.session_state.get("decision_evidence_json", "[]"))
        study_evaluation = evaluate_study_sections(sections_payload, current_evidence)
        summary_rows = build_study_section_summary_rows(study_evaluation, is_ar=is_ar)
        st.dataframe(summary_rows, use_container_width=True, hide_index=True)
        linked_fields = sum(item["sourced_fields"] for item in study_evaluation["sections"].values())
        completed_fields = sum(item["completed_fields"] for item in study_evaluation["sections"].values())
        st.metric(
            "المحاور المكتملة والمربوطة بمصدر حديث" if is_ar else "Completed topics linked to a current source",
            f"{linked_fields}/24",
            help="الربط لا يثبت أن المصدر يدعم الادعاء؛ يلزم فحص المحتوى والمنهجية والترخيص." if is_ar else "A link does not prove the source supports the claim; content, methodology, and reuse rights still require review.",
        )
        st.caption(
            f"تم إدخال محتوى في {completed_fields}/24 محوراً. كل الأقسام تظل بحاجة إلى مراجعة بشرية متخصصة."
            if is_ar else
            f"Content entered for {completed_fields}/24 topics. Every section still requires qualified human review."
        )
        for section_id, item in study_evaluation["sections"].items():
            if item["unsupported_evidence_ids"]:
                st.warning(
                    f'{item["title_ar"] if is_ar else item["title_en"]}: '
                    + (("معرّفات غير صالحة أو ليست أدلة مصدرية: " if is_ar else "Invalid or non-sourced evidence IDs: "))
                    + ", ".join(item["unsupported_evidence_ids"])
                )
            if item["stale_evidence_ids"]:
                st.warning(
                    f'{item["title_ar"] if is_ar else item["title_en"]}: '
                    + (("أدلة قديمة: " if is_ar else "Stale evidence: "))
                    + ", ".join(item["stale_evidence_ids"])
                )
        st.info(
            "دليل المصادر المقترح فهرس استكشافي فقط؛ لم يتم جلب البيانات آلياً أو التحقق من كل رابط/ترخيص. استخدم سجلاً موثقاً لكل رقم أو ادعاء."
            if is_ar else
            "The suggested-source directory is for discovery only; data has not been ingested automatically and every URL/license is not verified. Create a traceable evidence record for each material claim."
        )
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        st.error(
            f"تعذر تقييم أقسام الدراسة: {exc}" if is_ar else
            f"Study sections could not be evaluated: {exc}"
        )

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
        "adv_asset", "adv_salvage", "adv_life", "adv_wc", "adv_maintenance_capex", "adv_maintenance_schedule", "adv_loan",
        "adv_rate", "adv_term",
        "mfg_capacity", "mfg_utilization", "mfg_price", "mfg_variable_cost",
        "mfg_fixed_costs", "mcf_months", "mcf_revenue", "mcf_costs",
        "mcf_schedule_mode", "mcf_revenue_series", "mcf_cost_series",
        "mcf_wc_method", "mcf_wc", "mcf_receivables_days",
        "mcf_inventory_days", "mcf_payable_days", "report_project_name",
        "mc_crop_count", "mc_available_land", "mc_shared_fixed",
        "study_country_code", "study_sections_json", "decision_evidence_json",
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
