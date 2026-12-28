"""Renderer for the "multi crop" tab."""
import streamlit as st
from core.multi_crop_agriculture import calculate_multi_crop_economics
from core.reporting import build_excel_report, build_pdf_report


def render_multi_crop_tab(ctx):
    currency = ctx.currency
    fmt_money = ctx.fmt_money
    is_ar = ctx.is_ar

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
        pdf_bytes = build_pdf_report(
            report_name, currency, report_summary, [],
            is_ar=is_ar,
            additional_tables={("اقتصاديات المحاصيل" if is_ar else "Crop economics"): crop_report_rows},
        )
        excel_bytes = build_excel_report(
            report_name, currency, report_summary, [],
            additional_tables={("اقتصاديات المحاصيل" if is_ar else "Crop economics"): crop_report_rows},
        )
        report_col1, report_col2 = st.columns(2)
        with report_col1:
            st.download_button(
                "تنزيل تقرير PDF" if is_ar else "Download PDF report",
                data=pdf_bytes, file_name="multi_crop_feasibility_report.pdf",
                mime="application/pdf", key="mc_pdf_report", use_container_width=True,
            )
        with report_col2:
            st.download_button(
                "تنزيل تقرير Excel" if is_ar else "Download Excel report",
                data=excel_bytes, file_name="multi_crop_feasibility_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="mc_excel_report", use_container_width=True,
            )
    except ValueError as exc:
        st.error(
            f"تعذر حساب نموذج المحاصيل: {exc}" if is_ar else
            f"Multi-crop model could not be calculated: {exc}"
        )
    st.warning(
        "هذا نموذج تشغيلي سنوي أولي، ولا يستنتج توافق الدورة الزراعية أو مواعيد الزراعة أو المياه أو التربة أو تفاعل الغلة أو التخزين أو الفاقد أو موسمية الأسعار أو الضرائب أو التمويل أو الإنفاق الرأسمالي."
        if is_ar else
        "This is an annual operating model. It does not infer crop rotation, planting calendars, water, soil, yield interactions, storage, post-harvest losses, price seasonality, taxes, financing, or capital expenditure."
    )
