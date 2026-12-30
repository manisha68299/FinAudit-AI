import html
import io
import json
import os
import re

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from fpdf import FPDF

API = os.getenv("API", "http://localhost:8000")
st.set_page_config(page_title="FinAudit AI", page_icon="⚖️", layout="wide")
state = st.session_state
state.setdefault("page", "Dashboard")
state.setdefault("log", [])


def call(method, path, **kwargs):
    res = requests.request(method, f"{API}/company{path}", timeout=120, **kwargs)
    if not res.ok:
        st.error(res.text)
        st.stop()
    return res.json()


def to_number(value):
    """Handles 1,23,000  ₹500  (200) for negatives. Returns None if not a number."""
    s = str(value).strip()
    negative = s.startswith("(") and s.endswith(")")
    s = re.sub(r"[,\s₹$€£()]|Rs\.?|INR", "", s)
    try:
        number = float(s)
    except ValueError:
        return None
    return None if pd.isna(number) else (-number if negative else number)


def read_stream(path):
    with requests.post(f"{API}/company{path}", stream=True, timeout=120) as res:
        if not res.ok:
            st.error(res.text)
            return
        for line in res.iter_lines():
            if line.startswith(b"data: "):
                data = json.loads(line[6:])
                if "error" in data:
                    st.error(data["error"])
                yield data.get("text", "")



SHADES = ["#10A37F", "#3B82C4", "#8B6FD6", "#E0A43A"]
RISK = {"High": "#D9534F", "Medium": "#E58A2B", "Low": "#C9A227"}


def go(page, item=None):
    state.page, state.item = page, item


def chart(fig):
    fig.update_layout(template="plotly_dark" if dark else "plotly_white", paper_bgcolor=box, plot_bgcolor=box, font_color=ink,
                      margin=dict(l=10, r=10, t=45, b=10), height=360, legend_title_text="")
    st.plotly_chart(fig, width="stretch", theme=None)


def card(column, icon, value, label, colour):
    column.markdown(f'<div class="box" style="text-align:center;min-height:165px">{icon}<div style="font-size:2rem;'
                    f'font-weight:700;color:{colour}">{value}</div>{label}</div>', unsafe_allow_html=True)


def table(headings, rows):
    head = "".join(f"<th>{h}</th>" for h in headings)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    st.markdown(f'<div class="box"><table><tr>{head}</tr>{body}</table></div>', unsafe_allow_html=True)


def badge(risk):
    colour = RISK.get(risk, "#10A37F")
    return f'<span class="badge" style="background:{colour}">{"Normal" if risk == "Not flagged" else risk}</span>'


def change(value):
    if value is None:
        return "n/a"
    return f'<b style="color:{"#10A37F" if value >= 0 else "#E5383B"}">{"▲" if value >= 0 else "▼"} {value:+.1f}%</b>'


def pdf_bytes(text):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    clean = text.replace("₹", "Rs. ").replace("**", "").replace("#", "")
    pdf.multi_cell(0, 6, clean.encode("latin-1", "replace").decode("latin-1"))
    return bytes(pdf.output())


saved = call("GET", "/statements")
review = state.get("review")
companies = sorted({s["company"] for s in saved})
flagged = [r for r in review["rows"] if r["risk"] != "Not flagged"] if review else []

with st.sidebar:
    st.markdown('<div style="text-align:center;font-size:2.4rem">⚖️</div>'
                '<h2 style="text-align:center">FinAudit AI</h2>'
                '<p style="text-align:center">Smart Audit. Safer Decisions.</p>', unsafe_allow_html=True)
    for icon, name in [("home", "Dashboard"), ("upload", "Upload Statements"), ("compare_arrows", "Comparison"),
                       ("warning", "Anomaly Detection"), ("smart_toy", "AI Explanation"), ("description", "Audit Reports")]:
        st.button(name, icon=f":material/{icon}:", on_click=go, args=(name,), width="stretch",
                  type="primary" if state.page == name else "secondary")
    dark = st.toggle("Dark mode", key="dark")
    st.markdown("🟢 System Online")

bg, box, ink, line, soft = (("#0F1513", "#17201D", "#E6F0ED", "#2A3A35", "#14302A") if dark else
                            ("#F7F9F8", "#FFFFFF", "#1F2A27", "#E3E9E7", "#E7F6F1"))
# Change Streamlit's own theme too, so tables, menus and popups follow the mode
theme = {"theme.base": "dark" if dark else "light", "theme.primaryColor": "#10A37F",
         "theme.backgroundColor": bg, "theme.secondaryBackgroundColor": box, "theme.textColor": ink}
if any(st.get_option(k) != v for k, v in theme.items()):
    for k, v in theme.items():
        st.config.set_option(k, v)
    st.rerun()

st.markdown(f"""<style>
            [data-testid="stButtonGroup"] [role="radiogroup"] {{display:flex; width:100%; gap:0; padding:4px;
    border:1px solid #10A37F; border-radius:16px;}}
[data-testid="stButtonGroup"] button {{flex:1 !important; max-width:none !important; margin:0 !important;
    border:0 !important; border-radius:12px !important; box-shadow:none !important; background:transparent !important;}}
[data-testid="stButtonGroup"] button[data-selected="true"] {{background:#10A37F !important;}}
[data-testid="stButtonGroup"] button[data-selected="true"] p {{color:#fff !important;}}
[data-testid="stToolbarActions"], [data-testid="stAppDeployButton"], #MainMenu, footer {{display:none;}}
.stApp, header[data-testid="stHeader"] {{background:{bg};}}
.block-container {{max-width:1150px; padding-top:3.5rem;}}
[data-testid="stSidebar"] {{background:{box}; border-right:1px solid {line};}}
[data-testid="stSidebar"] button, [data-testid="stSidebar"] button > div {{justify-content:flex-start;}}
[data-testid="stSidebar"] button {{border:0; background:transparent; min-height:44px;}}
[data-testid="stSidebar"] button:hover, [data-testid="stSidebar"] button[kind="primary"] {{background:{soft};}}
[data-testid="stSidebar"] button[kind="primary"] * {{color:#10A37F;}}
.stApp [data-testid="stMain"] button {{border-radius:12px; min-height:42px;}}
[data-testid="stMain"] button[kind="primary"] p {{color:#fff;}}
.box {{background:{box}; color:{ink}; border:1px solid {line}; border-radius:14px; padding:16px; margin-bottom:12px; overflow-x:auto;}}
.box table {{width:100%; border-collapse:collapse;}}
.box th, .box td {{padding:10px; border:0; border-bottom:1px solid {line}; text-align:left;}}
.badge {{color:#fff; border-radius:8px; padding:3px 12px; font-size:.85rem;}}
.st-key-uploadcard {{background:{box}; border-radius:18px; padding:24px;}}
[data-testid="stFileUploaderDropzone"] {{background:{soft}; border:2px dashed #10A37F; border-radius:18px;
    min-height:180px; flex-direction:column; justify-content:center; align-items:center; gap:10px;}}
</style>""", unsafe_allow_html=True)
page = state.page

if page == "Dashboard":
    st.header("Financial Statement Anomaly Detector")
    st.write("AI-powered audit assistant for faster and clearer financial analysis.")
    cols = st.columns(4)
    card(cols[0], "📄", len(saved), "Statements Uploaded", "#10A37F")
    card(cols[1], "📊", sum(len(s["rows"]) for s in saved), "Items Stored", "#10A37F")
    card(cols[2], "⚠️", len(flagged), "Anomalies (last run)", "#F77F00")
    card(cols[3], "❗", sum(r["risk"] == "High" for r in flagged), "High Risk", "#E5383B")
    a, b = st.columns(2)
    a.button("Upload a statement", on_click=go, args=("Upload Statements",), type="primary", width="stretch")
    b.button("Compare periods", on_click=go, args=("Comparison",), width="stretch")
    if not companies:
        st.info("No data yet. Start by uploading two periods for one company.")
    else:
        name = st.selectbox("Company", companies)
        mine = [s for s in saved if s["company"] == name]
        data = pd.DataFrame([{"period": s["period"], "item": r["name"], "amount": r["value"]}
                             for s in mine for r in s["rows"]])
        top = data.groupby("item").amount.max().nlargest(4).index
        chart(px.line(data[data["item"].isin(top)], x="period", y="amount", color="item", markers=True,
                      title="Trend of the four largest items", color_discrete_sequence=SHADES))
        left, right = st.columns(2)
        with left:
            latest = data[data.period == mine[-1]["period"]].sort_values("amount")
            chart(px.bar(latest, x="amount", y="item", orientation="h",
                         title=f"Breakdown: {mine[-1]['period']}", color_discrete_sequence=SHADES))
        with right:
            if flagged:
                chart(px.pie(pd.DataFrame(flagged), names="risk", hole=0.6, title="Anomalies by risk",
                             color="risk", color_discrete_map=RISK))
            else:
                st.info("Run a comparison to see the risk chart.")
    st.subheader("Recent statements")
    table(["Company", "Period", "Items"], [[html.escape(s["company"]), html.escape(s["period"]), len(s["rows"])]
                                           for s in saved[-5:]] or [["Nothing uploaded", "", ""]])
    st.subheader("Recent activity")
    table(["This session"], [[html.escape(x)] for x in state.log[-4:][::-1]] or [["Nothing yet"]])

elif page == "Upload Statements":
    st.header("Upload Financial Statements")
    with st.columns([1, 5, 1])[1], st.container(border=True, key="uploadcard"):
        st.subheader("Upload")
        
        mode = st.segmented_control("Source", ["CSV file", "Paste data"], default="CSV file",
                                    label_visibility="collapsed", width="stretch")
        company = st.text_input("Company name")
        raw, source = b"", "Pasted data"
        if mode == "Paste data":
            raw = st.text_area("Paste CSV text, with headings in the first line", height=180).encode()
        else:
            file = st.file_uploader("Browse computer files or drop a CSV (maximum 10 MB)", type="csv")
            if file:
                raw, source = file.getvalue(), file.name
        if len(raw) > 10 * 1024 * 1024:
            st.error("The file is larger than 10 MB.")
            st.stop()
        if raw.strip():
            try:
                data = pd.read_csv(io.BytesIO(raw), sep=None, engine="python", dtype=str, encoding="utf-8-sig")
            except (ValueError, UnicodeError) as error:
                st.error(f"Save the file as CSV UTF-8 and try again. ({error})")
                st.stop()
            numeric = [c for c in data.columns[1:] if data[c].map(to_number).notna().mean() > 0.5]
            if not numeric:
                st.error("No amount column found. The first line must contain headings.")
                st.stop()
            st.caption(f"{source} · {len(data)} rows · Columns: {', '.join(data.columns)}")
            a, b, c = st.columns(3)
            label_col = a.selectbox("Item name column", list(data.columns))
            value_col = b.selectbox("Amount column", numeric)
            period = c.text_input("Reporting period", value_col if re.search(r"\d{2}", value_col) else "")
            rows = pd.DataFrame({"original": data[label_col].fillna("").str.strip(),
                                 "value": data[value_col].map(to_number)})
            good = rows[(rows.original != "") & rows.value.notna()].copy()
            if len(rows) > len(good):
                st.warning(f"{len(rows) - len(good)} rows skipped (no name or amount).")
            key = f"{company}|{period}|{hash(raw)}|{label_col}|{value_col}"
            if st.button("Load", type="primary"):
                known = sorted({r["name"] for s in saved if s["company"] == company.strip() for r in s["rows"]})
                with st.spinner("Reading item names..."):
                    state.names = call("POST", "/normalize",
                                       json={"labels": good.original.tolist(), "known": known})
                state.key = key
            if state.get("key") == key:
                good.insert(1, "name", good.original.map(lambda x: state.names.get(x, x)))
                st.caption("Check every row before saving. You can edit names and amounts.")
                edited = st.data_editor(good, hide_index=True, width="stretch", disabled=["original"])
                if st.button("Confirm and save", type="primary"):
                    call("POST", "/statements", json={"company": company, "period": period,
                                                      "rows": edited.dropna().to_dict("records")})
                    state.log.append(f"{company} {period} statement uploaded")
                    st.success("Saved. Upload the other period, then open Comparison.")

elif page == "Comparison":
    st.header("Statement Comparison")
    if not companies:
        st.info("Upload two statements for a company first.")
        st.stop()
    company = st.selectbox("Company", companies)
    periods = [s["period"] for s in saved if s["company"] == company]
    a, b, c = st.columns(3)
    previous = a.selectbox("Previous period", periods)
    current = b.selectbox("Current period", periods, index=len(periods) - 1)
    threshold = c.number_input("Threshold %", 1, 100, 15)
    if st.button("Compare and detect", type="primary"):
        state.review = review = call("POST", "/compare", json={
            "company": company, "previous": previous, "current": current, "threshold": threshold / 100})
        state.company, state.threshold = company, threshold
        state.date = pd.Timestamp.now().strftime("%d %b %Y")
        state.explain, state.memo = {}, ""
        count = sum(r["risk"] != "Not flagged" for r in review["rows"])
        state.log.append(f"Analysis completed: {count} anomalies found")
    if review:
        st.write(f"**{state.company}**: {review['previous']} compared with {review['current']}")
        table(["Item", "Previous", "Current", "Difference", "Change", "Status"],
              [[html.escape(r["item"]), f'{r["previous"]:,.0f}', f'{r["current"]:,.0f}',
                f'{r["current"] - r["previous"]:+,.0f}', change(r["change_pct"]),
                "Increase" if r["current"] > r["previous"] else
                "Decrease" if r["current"] < r["previous"] else "Unchanged"] for r in review["rows"]])
        if review["rows"]:
            data = pd.DataFrame(review["rows"])
            chart(px.bar(data, x="item", y=["previous", "current"], barmode="group",
                         title="Previous and current values", color_discrete_sequence=["#8FA7A0", "#10A37F"]))
            chart(px.bar(data.dropna(subset=["change_pct"]), x="change_pct", y="item", orientation="h",
                         title="Percentage change by item", color_discrete_sequence=SHADES))
        if review["unmatched"]:
            st.warning("Only in one statement: " + ", ".join(review["unmatched"]))

elif not review:
    st.header(page)
    st.info("Open Comparison and run it first.")

elif page == "Anomaly Detection":
    st.header("Detected Anomalies")
    st.write(f"{state.company}: {review['previous']} → {review['current']}. "
             "These are unusual changes to check, not proof of fraud.")
    for col, label in zip(st.columns(4), ["All", "High", "Medium", "Low"]):
        col.metric(f"{label} anomalies", sum(label in ("All", r["risk"]) for r in flagged))
    search = st.text_input("Search item")
    choice = st.selectbox("Risk filter", ["All Risks", "High", "Medium", "Low", "Not flagged"])
    widths = [3, 2, 3, 2, 2]
    for col, title in zip(st.columns(widths), ["Item", "Change", "From → To", "Risk", "Action"]):
        col.markdown(f"**{title}**")
    for i, r in enumerate(review["rows"]):
        if choice in ("All Risks", r["risk"]) and search.lower() in r["item"].lower():
            cols = st.columns(widths)
            cols[0].write(r["item"])
            if r["risk"] != "Not flagged":
                cols[0].caption(f"Change is above the {state.threshold}% threshold")
            cols[1].markdown(change(r["change_pct"]), unsafe_allow_html=True)
            cols[2].write(f'{r["previous"]:,.0f} → {r["current"]:,.0f}')
            cols[3].markdown(badge(r["risk"]), unsafe_allow_html=True)
            if r["risk"] != "Not flagged":
                cols[4].button("Explain", key=f"x{i}", on_click=go, args=("AI Explanation", r["item"]))
    st.error(f"{len(flagged)} potential anomalies require attention.")

elif page == "AI Explanation":
    st.header("AI Explanation")
    if not flagged:
        st.success("No item crossed the threshold.")
        st.stop()
    items = [r["item"] for r in flagged]
    item = st.selectbox("Anomaly", items, index=items.index(state.item) if state.get("item") in items else 0)
    r = flagged[items.index(item)]
    st.markdown(f'<div class="box">{badge(r["risk"])} <b>{html.escape(item)}</b> {change(r["change_pct"])}</div>',
                unsafe_allow_html=True)
    state.setdefault("explain", {})
    password = os.getenv("DEMO_PASSWORD")
    if password and not state.get("ok"):
        if st.text_input("Demo password", type="ChooseAStrongOne") == password:
            state.ok = True
            st.rerun()
        st.stop()
    if st.button("Generate explanation", type="primary"):
        from urllib.parse import quote
        live = st.empty()
        with live.container():
            state.explain[item] = st.write_stream(read_stream(f"/reviews/{review['id']}/explain?item={quote(item)}"))
        live.empty()
    st.markdown(state.explain.get(item, ""))

else:
    st.header("Audit Report")
    st.write(f"**{state.company}** · {review['previous']} → {review['current']} · Analysed {state.date}")
    for col, label in zip(st.columns(3), ["High", "Medium", "Low"]):
        col.metric(f"{label} risk", sum(r["risk"] == label for r in flagged))
    if st.button("Generate memo", type="primary"):
        live = st.empty()
        with live.container():
            state.memo = st.write_stream(read_stream(f"/reviews/{review['id']}/memo"))
        live.empty()
        if state.memo:
            state.log.append("Audit memo generated")
    if state.get("memo"):
        st.success("Audit memo generated. Review it before use.")
        st.download_button("Download PDF", pdf_bytes(state.memo), "audit_memo.pdf", "application/pdf")
        with st.container(border=True):
            st.markdown(state.memo)