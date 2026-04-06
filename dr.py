import pandas as pd
import streamlit as st
import re
import io
import plotly.express as px

st.set_page_config(
    page_title="Hospital Waiting Time Dashboard",
    page_icon="🏥",
    layout="wide"
)

st.markdown("""
<style>
    .main {
        background-color: #f6f8fb;
    }

    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        padding-left: 2rem;
        padding-right: 2rem;
    }

    .dashboard-title {
        font-size: 32px;
        font-weight: 800;
        color: #0f172a;
        margin-bottom: 4px;
    }

    .dashboard-subtitle {
        font-size: 15px;
        color: #475569;
        margin-bottom: 18px;
    }

    .metric-card {
        background: white;
        padding: 18px 20px;
        border-radius: 16px;
        box-shadow: 0 4px 14px rgba(0,0,0,0.06);
        border: 1px solid #e2e8f0;
        margin-bottom: 12px;
    }

    .metric-label {
        font-size: 14px;
        color: #64748b;
        margin-bottom: 8px;
        font-weight: 600;
    }

    .metric-value {
        font-size: 28px;
        font-weight: 800;
        color: #0f172a;
    }

    .section-card {
        background: white;
        padding: 18px 20px;
        border-radius: 18px;
        box-shadow: 0 4px 14px rgba(0,0,0,0.05);
        border: 1px solid #e2e8f0;
        margin-top: 14px;
        margin-bottom: 18px;
    }

    .section-title {
        font-size: 20px;
        font-weight: 800;
        color: #0f172a;
        margin-bottom: 8px;
    }

    .small-note {
        color: #64748b;
        font-size: 13px;
        margin-bottom: 8px;
    }

    .stDownloadButton > button {
        width: 100%;
        border-radius: 12px;
        height: 44px;
        font-weight: 700;
        background-color: #0f62fe;
        color: white;
        border: none;
    }

    .stDownloadButton > button:hover {
        background-color: #084cdf;
        color: white;
    }

    div[data-testid="stDataFrame"] {
        border-radius: 12px;
        overflow: hidden;
        border: 1px solid #e2e8f0;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="dashboard-title">🏥 Patient Waiting Time Dashboard</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="dashboard-subtitle">Upload your Excel file and get waiting time analysis, hourly load, patient split, and downloadable report.</div>',
    unsafe_allow_html=True
)

with st.sidebar:
    st.header("📂 Upload & Info")
    st.write("Upload hospital waiting time Excel file.")
    st.write("Supported format: .xlsx")
    st.write("Dashboard includes:")
    st.write("- Waiting time analysis")
    st.write("- Hourly load")
    st.write("- High waiting patients")
    st.write("- Category-wise split")
    st.write("- Excel report download")

file = st.file_uploader("Upload Excel File", type=["xlsx"])

if file:
    df = pd.read_excel(file)
    df.columns = df.columns.str.strip().str.lower()

    def find_col(keys):
        for col in df.columns:
            for k in keys:
                if k in col:
                    return col
        return None

    name_col = find_col(["patient", "name"])
    mr_col = find_col(["mr"])
    time_col = find_col(["time", "waiting"])
    date_col = find_col(["date", "datetime", "token", "registered", "created"])

    if not name_col or not mr_col or not time_col:
        st.error("Required columns missing")
        st.write("Available columns:", list(df.columns))
        st.stop()

    def is_valid_row(x):
        x = str(x).strip()
        if x == "":
            return False
        if re.search(r"\S+@\S+", x):
            return False
        if re.fullmatch(r"[-,./\\ ]+", x):
            return False
        return True

    df = df[df[name_col].apply(is_valid_row)].copy()

    def clean_name(x):
        x = str(x)
        x = re.sub(r"\S+@\S+", "", x)
        x = re.sub(r"\d{6,}", "", x)
        x = re.sub(r"[^a-zA-Z\s]", "", x)
        return x.strip()

    df["Patient Name"] = df[name_col].apply(clean_name)

    def clean_time(x):
        try:
            x = str(x).upper().strip().replace(" ", "")
            x = x.replace("HRS", "H").replace("HR", "H").replace("HOURS", "H").replace("HOUR", "H")
            x = x.replace("MINS", "M").replace("MIN", "M").replace("MINUTES", "M").replace("MINUTE", "M")

            h = 0
            m = 0

            h_match = re.search(r"(\d+)H", x)
            m_match = re.search(r"(\d+)M", x)

            if h_match:
                h = int(h_match.group(1))
            if m_match:
                m = int(m_match.group(1))

            if not h_match and not m_match:
                return None

            return h * 60 + m
        except:
            return None

    df["Minutes"] = df[time_col].apply(clean_time)
    df = df[df["Minutes"].notna()].copy()

    df["Waiting Time"] = df["Minutes"].apply(lambda x: f"{int(x)//60} H {int(x)%60} M")
    df.rename(columns={mr_col: "MR No"}, inplace=True)

    waiting_order = [
        "<2 hrs",
        "2-3 hrs",
        "3-4 hrs",
        "4-5 hrs",
        "5-6 hrs",
        "6-7 hrs",
        "7-8 hrs",
        ">8 hrs"
    ]

    def waiting_category(x):
        if x < 120:
            return "<2 hrs"
        elif x < 180:
            return "2-3 hrs"
        elif x < 240:
            return "3-4 hrs"
        elif x < 300:
            return "4-5 hrs"
        elif x < 360:
            return "5-6 hrs"
        elif x < 420:
            return "6-7 hrs"
        elif x < 480:
            return "7-8 hrs"
        else:
            return ">8 hrs"

    df["Category"] = df["Minutes"].apply(waiting_category)
    df["Category"] = pd.Categorical(df["Category"], categories=waiting_order, ordered=True)

    hourly_order = [
        "6-7 AM",
        "7-8 AM",
        "8-9 AM",
        "9-10 AM",
        "10-11 AM",
        "11-12 PM",
        "12-1 PM",
        "1-2 PM",
        "2-3 PM",
        "3-4 PM",
        "4-5 PM",
        "5-6 PM",
        "6-7 PM",
        "7-8 PM"
    ]

    hourly_display = None

    if date_col:
        dt_series = pd.to_datetime(df[date_col], errors="coerce")
        df["Hour"] = dt_series.dt.hour

        def hour_range_label(hour):
            if pd.isna(hour):
                return None
            hour = int(hour)
            mapping = {
                6: "6-7 AM",
                7: "7-8 AM",
                8: "8-9 AM",
                9: "9-10 AM",
                10: "10-11 AM",
                11: "11-12 PM",
                12: "12-1 PM",
                13: "1-2 PM",
                14: "2-3 PM",
                15: "3-4 PM",
                16: "4-5 PM",
                17: "5-6 PM",
                18: "6-7 PM",
                19: "7-8 PM"
            }
            return mapping.get(hour, None)

        df["Hourly Load Label"] = df["Hour"].apply(hour_range_label)
        df["Hourly Load Label"] = pd.Categorical(
            df["Hourly Load Label"],
            categories=hourly_order,
            ordered=True
        )

    df = df.sort_values(["Category", "Minutes"], ascending=[True, True])

    final_df = df[["Patient Name", "MR No", "Waiting Time", "Category"]]

    total_patients = len(final_df)
    avg_wait = round(df["Minutes"].mean(), 1) if len(df) > 0 else 0
    max_wait = int(df["Minutes"].max()) if len(df) > 0 else 0
    high_wait_count = int((df["Minutes"] >= 300).sum()) if len(df) > 0 else 0

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Total Patients</div>
            <div class="metric-value">{total_patients}</div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Average Wait (Min)</div>
            <div class="metric-value">{avg_wait}</div>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Maximum Wait (Min)</div>
            <div class="metric-value">{max_wait}</div>
        </div>
        """, unsafe_allow_html=True)

    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">High Waiting Patients</div>
            <div class="metric-value">{high_wait_count}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📊 Waiting Time Analysis</div>', unsafe_allow_html=True)
    st.markdown('<div class="small-note">Hover on each bar to view exact patient count.</div>', unsafe_allow_html=True)

    waiting_counts = df["Category"].value_counts().reindex(waiting_order, fill_value=0)
    waiting_display = pd.DataFrame({
        "Category": waiting_order,
        "Patient Count": waiting_counts.values
    })

    waiting_colors = {
        "<2 hrs": "#22c55e",
        "2-3 hrs": "#84cc16",
        "3-4 hrs": "#eab308",
        "4-5 hrs": "#f59e0b",
        "5-6 hrs": "#f97316",
        "6-7 hrs": "#ef4444",
        "7-8 hrs": "#dc2626",
        ">8 hrs": "#991b1b"
    }

    fig_wait = px.bar(
        waiting_display,
        x="Category",
        y="Patient Count",
        text="Patient Count",
        color="Category",
        color_discrete_map=waiting_colors,
        title="Waiting Time Analysis"
    )

    fig_wait.update_traces(
        textposition="outside",
        hovertemplate="<b>%{x}</b><br>Patient Count: %{y}<extra></extra>"
    )

    fig_wait.update_layout(
        height=430,
        showlegend=False,
        xaxis_title="Waiting Time Range",
        yaxis_title="Patient Count",
        plot_bgcolor="white",
        paper_bgcolor="white",
        hoverlabel=dict(bgcolor="white", font_size=13),
        margin=dict(l=20, r=20, t=60, b=20)
    )

    fig_wait.update_xaxes(showgrid=False)
    fig_wait.update_yaxes(showgrid=True, gridcolor="#e5e7eb")

    st.plotly_chart(fig_wait, use_container_width=True)
    st.dataframe(waiting_display, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    if date_col and "Hourly Load Label" in df.columns:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.markdown('<div class="section-title">⏰ Hourly Load</div>', unsafe_allow_html=True)
        st.markdown('<div class="small-note">Hover on each bar to view exact patient count.</div>', unsafe_allow_html=True)

        hourly_counts = df["Hourly Load Label"].value_counts().reindex(hourly_order, fill_value=0)
        hourly_display = pd.DataFrame({
            "Hour Range": hourly_order,
            "Patient Count": hourly_counts.values
        })

        fig_hour = px.bar(
            hourly_display,
            x="Hour Range",
            y="Patient Count",
            text="Patient Count",
            title="Hourly Load"
        )

        fig_hour.update_traces(
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Patient Count: %{y}<extra></extra>"
        )

        fig_hour.update_layout(
            height=430,
            showlegend=False,
            xaxis_title="Hour Range",
            yaxis_title="Patient Count",
            plot_bgcolor="white",
            paper_bgcolor="white",
            hoverlabel=dict(bgcolor="white", font_size=13),
            margin=dict(l=20, r=20, t=60, b=20)
        )

        fig_hour.update_xaxes(showgrid=False)
        fig_hour.update_yaxes(showgrid=True, gridcolor="#e5e7eb")

        st.plotly_chart(fig_hour, use_container_width=True)
        st.dataframe(hourly_display, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">🚨 High Waiting Patients (>5 hrs)</div>', unsafe_allow_html=True)

    high_delay = df[df["Minutes"] >= 300][["Patient Name", "MR No", "Waiting Time", "Category"]]
    st.dataframe(high_delay, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📋 Category-wise Patient Details</div>', unsafe_allow_html=True)

    for cat in waiting_order:
        cat_df = df[df["Category"] == cat][["Patient Name", "MR No", "Waiting Time"]]
        st.markdown(f"### {cat} - {len(cat_df)} Patients")
        st.dataframe(cat_df, use_container_width=True)

    st.markdown('</div>', unsafe_allow_html=True)

    output = io.BytesIO()

    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        final_df.to_excel(writer, sheet_name="All Patients", index=False)

        for cat in waiting_order:
            cat_df = df[df["Category"] == cat][["Patient Name", "MR No", "Waiting Time"]]
            safe_sheet_name = cat.replace(">", "Above").replace("<", "Below").replace("-", "_").replace(" ", "")
            cat_df.to_excel(writer, sheet_name=safe_sheet_name[:31], index=False)

        waiting_display.to_excel(writer, sheet_name="Waiting Summary", index=False)

        if hourly_display is not None:
            hourly_display.to_excel(writer, sheet_name="Hourly Summary", index=False)

    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">⬇ Download Report</div>', unsafe_allow_html=True)

    st.download_button(
        "Download Single Excel File (All Sheets)",
        data=output.getvalue(),
        file_name="waiting_time_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    st.markdown('</div>', unsafe_allow_html=True)