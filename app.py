import streamlit as st

st.set_page_config(page_title="Arabic Feasibility AI", page_icon="📊", layout="wide")

st.title("📊 Arabic Feasibility AI")
st.caption("Open-source starter | أداة أولية للتحليل المالي ودراسات الجدوى")

language = st.sidebar.selectbox("Language / اللغة", ["العربية", "English"])
is_ar = language == "العربية"

st.sidebar.header("Project inputs" if not is_ar else "مدخلات المشروع")
currency = st.sidebar.text_input("Currency / العملة", value="USD")
initial_investment = st.sidebar.number_input(
    "Initial investment / الاستثمار المبدئي", min_value=0.0, value=50000.0, step=1000.0
)
monthly_revenue = st.sidebar.number_input(
    "Monthly revenue / الإيرادات الشهرية", min_value=0.0, value=12000.0, step=500.0
)
monthly_costs = st.sidebar.number_input(
    "Monthly operating costs / التكاليف التشغيلية الشهرية", min_value=0.0, value=8000.0, step=500.0
)
project_years = st.sidebar.number_input(
    "Project life (years) / عمر المشروع (سنوات)", min_value=1, max_value=30, value=5
)
discount_rate = st.sidebar.number_input(
    "Annual discount rate (%) / معدل الخصم السنوي (%)",
    min_value=0.0, max_value=100.0, value=15.0, step=0.5
) / 100

monthly_profit = monthly_revenue - monthly_costs
annual_profit = monthly_profit * 12
payback_months = initial_investment / monthly_profit if monthly_profit > 0 else None
roi = annual_profit / initial_investment * 100 if initial_investment > 0 else None

# Simplified annual cash-flow model: initial investment at year 0,
# followed by equal annual operating profit for the selected project life.
npv = -initial_investment
for year in range(1, int(project_years) + 1):
    npv += annual_profit / ((1 + discount_rate) ** year)

cash_flows = [-initial_investment] + [annual_profit] * int(project_years)

def calculate_irr(values):
    # Bisection search; returns None when a conventional sign-changing IRR is not found.
    low, high = -0.99, 10.0
    def f(rate):
        return sum(v / ((1 + rate) ** i) for i, v in enumerate(values))
    f_low, f_high = f(low), f(high)
    if f_low * f_high > 0:
        return None
    for _ in range(250):
        mid = (low + high) / 2
        f_mid = f(mid)
        if abs(f_mid) < 1e-7:
            return mid
        if f_low * f_mid <= 0:
            high = mid
            f_high = f_mid
        else:
            low = mid
            f_low = f_mid
    return (low + high) / 2

irr = calculate_irr(cash_flows)

if is_ar:
    st.subheader("ملخص النتائج المالية")
    st.info("هذه نسخة أولية تعليمية. النتائج تقديرية وتعتمد على المدخلات والافتراضات فقط.")
    labels = ["الربح التشغيلي الشهري", "الربح التشغيلي السنوي", "العائد السنوي على الاستثمار ROI", "فترة استرداد رأس المال", "صافي القيمة الحالية NPV", "معدل العائد الداخلي IRR"]
else:
    st.subheader("Financial summary")
    st.info("Early educational prototype. Results are estimates based only on the inputs and assumptions.")
    labels = ["Monthly operating profit", "Annual operating profit", "Annual return on investment (ROI)", "Payback period", "Net present value (NPV)", "Internal rate of return (IRR)"]

c1, c2, c3 = st.columns(3)
c1.metric(labels[0], f"{monthly_profit:,.2f} {currency}")
c2.metric(labels[1], f"{annual_profit:,.2f} {currency}")
c3.metric(labels[2], f"{roi:,.2f}%" if roi is not None else "N/A")

c4, c5, c6 = st.columns(3)
c4.metric(labels[3], f"{payback_months:,.1f} " + ("شهر" if is_ar else "months") if payback_months is not None else ("لا توجد فترة استرداد" if is_ar else "No payback"))
c5.metric(labels[4], f"{npv:,.2f} {currency}")
c6.metric(labels[5], f"{irr*100:,.2f}%" if irr is not None else ("غير متاح بهذه الافتراضات" if is_ar else "Not available for these assumptions"))

st.divider()
if is_ar:
    st.markdown("""
    **حدود النموذج الحالي**
    - يفترض ثبات الإيرادات والتكاليف التشغيلية طوال عمر المشروع.
    - لا يتضمن الضرائب أو التمويل أو الإهلاك أو رأس المال العامل أو القيمة التخريدية.
    - يتم احتساب ROI على أساس الربح التشغيلي السنوي مقارنة بالاستثمار المبدئي.
    - يجب مراجعة الافتراضات والنتائج بواسطة مختص قبل استخدامها في قرار استثماري.
    """)
else:
    st.markdown("""
    **Current model limitations**
    - Assumes revenue and operating costs remain constant over the project life.
    - Excludes taxes, financing, depreciation, working capital, and salvage value.
    - ROI is annual operating profit divided by initial investment.
    - Have assumptions and outputs reviewed by a qualified professional before making investment decisions.
    """)

st.caption("Arabic Feasibility AI — community project. Contributions and issue reports are welcome.")
