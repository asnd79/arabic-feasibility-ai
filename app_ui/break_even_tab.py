"""Renderer for the "break even" tab."""
import streamlit as st


def render_break_even_tab(ctx):
    break_even_units = ctx.break_even_units
    currency = ctx.currency
    is_ar = ctx.is_ar
    selling_price = ctx.selling_price
    variable_cost = ctx.variable_cost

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
