"""Merchant performance dashboard. Run: streamlit run app/dashboard.py"""
import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import assistant  # noqa: E402

BLUE, ORANGE, AQUA, GREY = "#257de0", "#f47230", "#00b894", "#666666"
CHANNEL = {"Chip": BLUE, "Swipe": ORANGE, "Online": AQUA}

st.set_page_config(page_title="Merchant Performance", layout="wide")


def q(sql, params=None):
    con = assistant.connect()
    try:
        return con.execute(sql, params or []).df()
    finally:
        con.close()


def style(fig, height=340, row_grid=True, **layout):
    fig.update_layout(height=height, margin=dict(l=10, r=30, t=10, b=10), font=dict(size=13),
                      legend=dict(orientation="h", y=1.12, x=0), bargap=0.3, **layout)
    fig.update_xaxes(gridcolor="rgba(128,128,128,.18)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(128,128,128,.18)", zeroline=False, showgrid=row_grid)
    st.plotly_chart(fig, width="stretch")


def bars(df, x, y, colour=BLUE, fmt="$,.0f", height=340, title=None):
    df = df.iloc[::-1]
    fig = go.Figure(go.Bar(x=df[x], y=df[y], orientation="h", marker=dict(color=colour, cornerradius=4),
                           texttemplate=f"%{{x:{fmt}}}", textposition="outside", cliponaxis=False,
                           hovertemplate=f"%{{y}}: %{{x:{fmt}}}<extra></extra>"))
    lo, hi = min(0, df[x].min()), max(0, df[x].max())
    pad = (hi - lo) * 0.18
    fig.update_xaxes(title=title, range=[lo - (pad if lo < 0 else 0), hi + pad], tickformat=fmt)
    style(fig, height, row_grid=False, showlegend=False)


st.title("Merchant performance and payment failures")
st.caption("Synthetic card transactions (IBM TabFormer), 2018–2019. These are not real customers or American Express data.")

groups = q("SELECT DISTINCT category_group FROM agg_category_month ORDER BY 1")["category_group"].tolist()
picked = st.multiselect("Category group (applies to the Overview tab)", groups, placeholder="All category groups")
sel = picked or groups

t1, t2, t3, t4, t5 = st.tabs(["Overview", "Growth drivers", "Payment failures", "Merchants", "Ask the data"])

with t1:
    k = q("""SELECT txn_year, SUM(approved_spend) spend, SUM(transactions) n,
                    SUM(approved_spend) / SUM(approved_purchases) ticket,
                    100.0 * SUM(failed_transactions) / SUM(transactions) fail
             FROM agg_category_month WHERE list_contains(?, category_group) GROUP BY 1""", [sel]).set_index("txn_year")
    a, b = k.loc[2019], k.loc[2018]
    c = st.columns(4)
    c[0].metric("Approved spend, 2019", f"${a.spend / 1e6:,.1f}M", f"{100 * (a.spend / b.spend - 1):+.2f}% vs 2018")
    c[1].metric("Transactions", f"{a.n:,.0f}", f"{100 * (a.n / b.n - 1):+.2f}% vs 2018")
    c[2].metric("Average purchase", f"${a.ticket:,.2f}", f"{100 * (a.ticket / b.ticket - 1):+.2f}% vs 2018")
    c[3].metric("Failure rate", f"{a.fail:.2f}%", f"{a.fail - b.fail:+.3f} pts vs 2018", delta_color="inverse")
    m = q("""SELECT txn_year, month(month_start) m, strftime(month_start, '%b') label, SUM(approved_spend) spend
             FROM agg_category_month WHERE list_contains(?, category_group) GROUP BY ALL ORDER BY 1, 2""", [sel])
    st.subheader("Monthly approved spend")
    fig = go.Figure()
    for year, colour in ((2018, GREY), (2019, BLUE)):
        d = m[m.txn_year == year]
        fig.add_scatter(x=d.label, y=d.spend, name=str(year), mode="lines+markers", line=dict(color=colour, width=2),
                        marker=dict(size=8), hovertemplate="%{y:$,.0f}")
    fig.update_yaxes(tickformat="$.3s")
    style(fig, hovermode="x unified")
    st.caption("The axis does not start at zero, so that monthly movement is visible.")

with t2:
    d = q("SELECT * FROM category_growth_drivers ORDER BY ABS(spend_change) DESC LIMIT 12").sort_values("spend_change", ascending=False)
    st.subheader("Largest changes in spend, 2018 to 2019")
    bars(d, "spend_change", "category", height=460, title="Change in approved spend")
    st.subheader("Was it more purchases, or bigger purchases?")
    st.caption("Volume effect + ticket effect = spend change.")
    st.dataframe(q("SELECT * FROM category_growth_drivers"), hide_index=True)

with t3:
    r = q("""SELECT reason, SUM(failed_value) failed, SUM(unrecovered_value) lost,
                    SUM(failures) n, SUM(failures * recovered_24h_pct) / SUM(failures) rec
             FROM failure_reasons_recovery GROUP BY 1 ORDER BY lost DESC""")
    c = st.columns(3)
    c[0].metric("Failed payment value, 2019", f"${r.failed.sum() / 1e6:,.2f}M")
    c[1].metric("Not recovered within 24 hours", f"${r.lost.sum() / 1e6:,.2f}M")
    c[2].metric("Failures where the customer came back", f"{(r.rec * r.n).sum() / r.n.sum():.1f}%")
    left, right = st.columns(2)
    with left:
        st.subheader("Unrecovered value by reason")
        bars(r, "lost", "reason")
    with right:
        st.subheader("Failure rate by channel, 2019")
        ch = q("""SELECT channel, 100.0 * SUM(failed_transactions) / SUM(transactions) rate
                  FROM agg_category_month WHERE txn_year = 2019 GROUP BY 1 ORDER BY 2 DESC""")
        bars(ch, "rate", "channel", colour=[CHANNEL[x] for x in ch.channel[::-1]], fmt=".2f", title="% of transactions")
    st.subheader("Where to act first: fixable failures")
    st.caption("Technical glitches and online card-entry errors that customers did not recover from. The win-back column assumes 25%.")
    st.dataframe(q("SELECT * FROM opportunity_sizing"), hide_index=True)

with t4:
    s = q("SELECT * FROM merchant_segments ORDER BY segment")
    st.subheader("Share of 2019 spend by merchant segment")
    bars(s, "share_of_spend_pct", "segment", fmt=".1f", height=240, title="% of approved spend")
    st.dataframe(s, hide_index=True)
    st.subheader("Established merchants whose spend fell 20% or more")
    st.dataframe(q("SELECT * FROM declining_merchants"), hide_index=True)
    st.subheader("Top 10 merchants in each category group")
    st.dataframe(q("SELECT * FROM top_merchants_by_category"), hide_index=True)

with t5:
    st.write("Ask in plain English. The assistant writes a read-only query, and the numbers come from the database.")
    if not assistant.configured():
        st.info("To turn this on, set LLM_API_KEY and LLM_MODEL before starting the app. See the README.")
    text = st.text_input("Question", placeholder="Which channel had the highest failure rate in 2019?",
                         disabled=not assistant.configured())
    if text:
        con = assistant.connect()
        try:
            sql, df = assistant.answer(con, text)
            if df is None:
                st.warning("That can't be answered from this data.")
            else:
                st.dataframe(df, hide_index=True)
                with st.expander("Query used"):
                    st.code(sql, language="sql")
        except Exception as e:  # show the reason instead of a stack trace
            st.error(f"Couldn't answer that: {e}")
        finally:
            con.close()
