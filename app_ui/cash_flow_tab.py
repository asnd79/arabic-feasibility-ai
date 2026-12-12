"""Renderer for the "cash flow" tab."""
import streamlit as st


def render_cash_flow_tab(ctx):
    cash_flows = ctx.cash_flows
    is_ar = ctx.is_ar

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
