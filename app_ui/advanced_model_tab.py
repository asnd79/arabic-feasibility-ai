"""Renderer for the "advanced model" tab."""
import streamlit as st
from core.advanced_model import build_project_cash_flows, calculate_straight_line_depreciation, reconcile_tax_loss_carryforward
from core.financial_engine import calculate_irr, calculate_npv, calculate_payback_from_cash_flows
from core.financing_model import (
    calculate_financing_metrics,
    derive_operating_cfads,
    parse_maintenance_capex_schedule,
)
from core.manufacturing_model import calculate_manufacturing_economics
from core.monthly_cash_flow import build_monthly_project_cash_flows, parse_monthly_series
from core.reporting import build_excel_report, build_pdf_report
from core.sensitivity import calculate_project_npv_sensitivity


def render_advanced_model_tab(ctx):
    currency = ctx.currency
    discount_rate = ctx.discount_rate
    discount_rate_pct = ctx.discount_rate_pct
    fmt_money = ctx.fmt_money
    initial_investment = ctx.initial_investment
    is_ar = ctx.is_ar
    monthly_costs = ctx.monthly_costs
    monthly_revenue = ctx.monthly_revenue
    project_years = ctx.project_years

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
            help="يُخصم من التدفق النقدي الحر للمشروع عند حساب NPV وIRR والاسترداد، ومن CFADS عند حساب DSCR؛ كل مقياس يستخدم أساسه النقدي المستقل." if is_ar else "Deducted from project free cash flow for NPV, IRR and payback, and from CFADS for DSCR; each metric uses its own separate cash-flow basis.",
        )
        adv_maintenance_schedule = st.text_input(
            "جدول صيانة سنوي اختياري، قيمة لكل سنة وبالترتيب (مثال: 0, 5000, 12000)" if is_ar else
            "Optional annual maintenance schedule, one value per year in order (example: 0, 5000, 12000)",
            key="adv_maintenance_schedule",
            help="اتركه فارغاً لاستخدام المبلغ الثابت أعلاه. عند إدخاله يجب توفير قيمة غير سالبة لكل سنة من عمر المشروع، ويحل الجدول محل المبلغ الثابت. يُخصم الإنفاق من التدفق النقدي الحر للمشروع ومن CFADS بصورة مستقلة، مرة واحدة في كل مقياس." if is_ar else
            "Leave blank to use the fixed annual amount above. When populated, enter one non-negative value for every project year; the schedule replaces the fixed amount. Maintenance CAPEX is deducted independently once from project free cash flow and once from CFADS.",
        )
        adv_tax_loss_cf = st.selectbox(
            "ترحيل الخسائر الضريبية" if is_ar else "Tax-loss carryforward",
            options=[0, 1],
            format_func=lambda mode: (
                ("غير مفعّل" if is_ar else "Off")
                if mode == 0 else
                ("مفعّل (بدون سقف أو انتهاء)" if is_ar else "On (no cap or expiry)")
            ),
            key="adv_tax_loss_cf",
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
        maintenance_capex_by_year = parse_maintenance_capex_schedule(
            adv_maintenance_schedule, int(project_years), adv_maintenance_capex
        )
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
            tax_loss_carryforward=bool(adv_tax_loss_cf),
            maintenance_capex_schedule=maintenance_capex_by_year,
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
                tax_loss_carryforward=bool(adv_tax_loss_cf),
                maintenance_capex_schedule=maintenance_capex_by_year,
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
            financing_result = calculate_financing_metrics(
                project_cash_flows=advanced_flows,
                loan_principal=loan_principal,
                annual_interest_rate=loan_rate_pct / 100,
                loan_term_years=int(loan_term),
                discount_rate=discount_rate,
                cfads_cash_flows=derive_operating_cfads(
                    advanced_result["annual_rows"]
                ),
            )
            loan_rows = financing_result["loan_schedule"]
            st.markdown("**تحليل التمويل وعائد المستثمر**" if is_ar else "**Financing and equity-return analysis**")
            finance_metrics = st.columns(3)
            finance_metrics[0].metric(
                "عائد حقوق المستثمر Equity IRR" if is_ar else "Equity IRR",
                f"{financing_result['equity_irr'] * 100:,.2f}%" if financing_result["equity_irr"] is not None else ("غير متاح" if is_ar else "N/A"),
            )
            finance_metrics[1].metric(
                "أدنى تغطية لخدمة الدين DSCR" if is_ar else "Minimum debt-service coverage (DSCR)",
                f"{financing_result['minimum_dscr']:.2f}x" if financing_result["minimum_dscr"] is not None else ("غير متاح" if is_ar else "N/A"),
            )
            finance_metrics[2].metric(
                "متوسط تغطية خدمة الدين" if is_ar else "Average DSCR",
                f"{financing_result['average_dscr']:.2f}x" if financing_result["average_dscr"] is not None else ("غير متاح" if is_ar else "N/A"),
            )
            st.caption(
                "يُحسب DSCR من التدفق التشغيلي المتاح لخدمة الدين بعد الضريبة وتغير رأس المال العامل، مع استبعاد حصيلة بيع الأصل والتحرير النهائي لرأس المال العامل؛ وقد تختلف المعالجة حسب شروط الممول."
                if is_ar else
                "DSCR uses operating cash available for debt service after operating tax and working-capital movements, excluding salvage proceeds and terminal working-capital release; lender definitions may differ."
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
                    ("إنفاق صيانة رأسمالي" if is_ar else "Maintenance CAPEX"): fmt_money(maintenance_capex_by_year[row["year"] - 1], currency) if row["year"] <= len(maintenance_capex_by_year) else ("غير متاح" if is_ar else "N/A"),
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
        (
            "تنبيه: نموذج الضريبة مبسط ولا يحسب ضريبة التصرف في الأصل أو قواعد الإهلاك المحلية. "
            "عند تفعيل ترحيل الخسائر، يفترض النموذج ترحيلاً عاماً بلا سقف أو انتهاء؛ وهذا افتراض سيناريو "
            "وليس تطبيقاً لقانون مصر أو السعودية أو أي ولاية ضريبية. راجع مختصاً محلياً. "
            "يتوقف الإهلاك بعد العمر الإنتاجي المدخل، وفترة الاسترداد بسيطة وغير مخصومة."
        ) if is_ar else (
            "Tax is simplified; disposal taxes and local tax-depreciation rules are not modeled. "
            "When enabled, loss carryforward is an uncapped, non-expiring generic scenario assumption, "
            "not a representation of Egyptian, Saudi, or other tax law. Obtain local tax review. "
            "Depreciation stops after the entered useful life; payback is simple and undiscounted."
        )
    )

    if advanced_result is not None:
        tax_loss_audit = (
            reconcile_tax_loss_carryforward(advanced_result["annual_rows"])
            if adv_tax_loss_cf else {
                "total_losses_generated": 0.0,
                "total_losses_used": 0.0,
                "closing_balance": 0.0,
            }
        )
        report_summary = {
            ("أساس التدفقات" if is_ar else "Cash-flow basis"): "تدفقات المشروع قبل التمويل" if is_ar else "Unlevered project cash flows",
            ("حالة التقرير" if is_ar else "Report status"): "تقديري مبني على مدخلات المستخدم" if is_ar else "Preliminary estimate based on user inputs",
            ("مدة المشروع (سنوات)" if is_ar else "Project life (years)"): int(project_years),
            ("الاستثمار المبدئي" if is_ar else "Initial investment"): initial_investment,
            ("إيرادات السنة الأولى" if is_ar else "Year 1 revenue"): adv_revenue,
            ("تكاليف التشغيل للسنة الأولى" if is_ar else "Year 1 operating costs"): adv_costs,
            ("نمو الإيرادات السنوي" if is_ar else "Annual revenue growth"): f"{adv_growth_pct:.2f}%",
            ("نمو تكاليف التشغيل السنوي" if is_ar else "Annual operating cost growth"): f"{adv_cost_growth_pct:.2f}%",
            ("رأس المال العامل (% من الإيرادات)" if is_ar else "Working capital (% of revenue)"): f"{adv_wc_pct:.2f}%",
            ("معدل الضريبة" if is_ar else "Tax rate"): f"{adv_tax_pct:.2f}%",
            ("ترحيل الخسائر الضريبية" if is_ar else "Tax-loss carryforward"): (
                ("مفعّل" if is_ar else "On") if adv_tax_loss_cf else ("غير مفعّل" if is_ar else "Off")
            ),
            ("إجمالي الخسائر الضريبية المتولدة" if is_ar else "Total tax losses generated"): tax_loss_audit["total_losses_generated"],
            ("إجمالي الخسائر الضريبية المستخدمة" if is_ar else "Total tax losses used"): tax_loss_audit["total_losses_used"],
            ("رصيد الخسائر الضريبية الختامي" if is_ar else "Closing tax-loss balance"): tax_loss_audit["closing_balance"],
            ("أساس ترحيل الخسائر" if is_ar else "Tax-loss carryforward basis"): (
                "افتراض عام بلا سقف أو انتهاء؛ ليس قاعدة ضريبية محلية" if is_ar
                else "Generic uncapped/no-expiry assumption; not local tax law"
            ) if adv_tax_loss_cf else (
                "غير مستخدم" if is_ar else "Not applied"
            ),
            ("الإهلاك السنوي" if is_ar else "Annual depreciation"): annual_depreciation,
            ("القيمة التخريدية" if is_ar else "Salvage proceeds"): adv_salvage,
            ("معدل الخصم" if is_ar else "Discount rate"): f"{discount_rate_pct:.2f}%",
            ("صافي القيمة الحالية NPV" if is_ar else "Net present value (NPV)"): round(adv_npv, 2),
            ("معدل العائد الداخلي IRR" if is_ar else "Internal rate of return (IRR)"): f"{adv_irr * 100:.2f}%" if adv_irr is not None else ("غير متاح" if is_ar else "N/A"),
            ("فترة الاسترداد البسيطة" if is_ar else "Simple payback period"): f"{adv_payback:.2f} " + ("سنة" if is_ar else "years") if adv_payback is not None else ("غير متاح" if is_ar else "N/A"),
            ("قيمة القرض" if is_ar else "Loan principal"): loan_principal,
            ("فائدة القرض السنوية" if is_ar else "Annual loan interest"): f"{loan_rate_pct:.2f}%" if loan_principal > 0 else ("لا يوجد" if is_ar else "None"),
            ("مدة القرض (سنوات)" if is_ar else "Loan term (years)"): int(loan_term) if loan_principal > 0 else ("لا يوجد" if is_ar else "None"),
        }
        if financing_result is not None:
            report_summary.update({
                ("معدل عائد حقوق المستثمر Equity IRR" if is_ar else "Equity IRR"): f"{financing_result['equity_irr'] * 100:.2f}%" if financing_result["equity_irr"] is not None else ("غير متاح" if is_ar else "N/A"),
                ("أدنى DSCR" if is_ar else "Minimum DSCR"): f"{financing_result['minimum_dscr']:.2f}x" if financing_result["minimum_dscr"] is not None else ("غير متاح" if is_ar else "N/A"),
                ("متوسط DSCR" if is_ar else "Average DSCR"): f"{financing_result['average_dscr']:.2f}x" if financing_result["average_dscr"] is not None else ("غير متاح" if is_ar else "N/A"),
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
        manufacturing_title = "اقتصاديات التصنيع" if is_ar else "Manufacturing economics"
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
                    f"تعذر إنشاء ملف PDF: {exc}" if is_ar else f"Could not generate PDF: {exc}"
                )
        with excel_col:
            try:
                excel_bytes = build_excel_report(
                    project_name, currency, report_summary,
                    advanced_result["annual_rows"], loan_rows,
                    additional_tables=additional_report_tables,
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
                    f"تعذر إنشاء ملف Excel: {exc}" if is_ar else f"Could not generate Excel: {exc}"
                )
