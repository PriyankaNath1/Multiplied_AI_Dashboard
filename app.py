import streamlit as st
import pandas as pd
import os
from dotenv import load_dotenv
from utils import load_and_clean_data, plot_bar
import google.generativeai as genai

# -----------------------------
# Load .env file FIRST
load_dotenv()

# -----------------------------
# Gemini Configuration (ONCE)
gemini_api_key = os.getenv("LLM_API")
if gemini_api_key:
    genai.configure(api_key=gemini_api_key)

# -----------------------------
# Page config
st.set_page_config(page_title="Near Miss Dashboard", layout="wide")
st.title("🚧 Near Miss Data Analysis Dashboard")
st.markdown("Interactive dashboard with AI-assisted insights for near-miss incidents.")

# -----------------------------
# Load data
@st.cache_data
def load_data():
    return load_and_clean_data("data/near_miss.json")

df = load_data()

# -----------------------------
# Sidebar - GEMINI TOGGLE
st.sidebar.header("🤖 Chat Mode")
chat_mode = st.sidebar.radio(
    "AI Response Mode:",
    ["📊 Local Rules (Fast)", "🧠 Gemini LLM (Smart)"],
    index=0
)

st.sidebar.header("Filters")

# Years: drop Unknown and NaN safely
years = sorted([y for y in df["year"].dropna().unique() if y != "Unknown"])
selected_years = st.sidebar.multiselect("Select Year(s)", years, default=years)

regions = sorted(df["region"].dropna().unique().tolist()) if "region" in df.columns else []
selected_regions = st.sidebar.multiselect("Select Region(s)", regions, default=regions)

filtered_df = df.copy()
if selected_years:
    filtered_df = filtered_df[filtered_df["year"].isin(selected_years)]
if selected_regions and "region" in filtered_df.columns:
    filtered_df = filtered_df[filtered_df["region"].isin(selected_regions)]

# Always update session_state so chatbot sees current filters
st.session_state.filtered_data = filtered_df

# -----------------------------
# Helpers
def _severity_numeric(s: pd.Series) -> pd.Series:
    """Convert severity_level column to numeric safely."""
    return pd.to_numeric(s, errors="coerce")

def generate_plot_insight(series: pd.Series, title: str, df_: pd.DataFrame) -> str:
    """Local insight text for a plotted series (works for numeric & string indexes)."""
    if series is None or len(series) == 0:
        return "No data available under the current filters."

    # Ensure sorted (we assume caller already sorts if needed)
    top_idx = series.index[0]
    top_val = float(series.iloc[0])
    total_plot = float(series.sum()) if float(series.sum()) != 0 else 1.0
    top_pct = (top_val / total_plot) * 100.0

    # Label formatting
    if title == "Severity Distribution":
        label = f"Level {top_idx}"
    elif title in ("Monthly Trend", "Weekly Trend"):
        label = f"{top_idx}"
    else:
        label = str(top_idx)

    # Extra contextual metrics where possible
    sev_count = 0
    if "severity_level" in df_.columns:
        sev_num = _severity_numeric(df_["severity_level"])
        sev_count = int((sev_num >= 3).sum(skipna=True))

    if title == "Severity Distribution":
        return f"Most incidents are at **{label}** ({int(top_val)}; {top_pct:.1f}%). High severity (≥3) count is {sev_count}."
    if title == "Top Categories":
        return f"Top category is **{label}** ({int(top_val)}; {top_pct:.1f}% of shown categories). Consider targeted controls for the top 3 categories."
    if title == "Region-wise":
        return f"Region hotspot is **{label}** ({int(top_val)} incidents). Compare staffing/workload and enforcement in this region."
    if title == "Monthly Trend":
        return f"Peak month is **{label}** ({int(top_val)} incidents). Review seasonal/project-phase drivers."
    if title == "Action Causes":
        return f"Top action cause is **{label}** ({int(top_val)}; {top_pct:.1f}% of shown causes). Prioritize corrective actions here."
    if title == "Unsafe Condition vs Behavior":
        return f"Most common type is **{label}** ({int(top_val)}). Use this to focus toolbox talks and observations."
    if title == "Behavior Types":
        return f"Most frequent behavior type is **{label}** ({int(top_val)}). Consider coaching + supervision checks for this behavior."
    if title == "LCV Analysis":
        return f"Dominant class is **{label}** ({int(top_val)}). If LCV is high, tighten traffic management and driver checks."
    if title == "High Severity by Region":
        return f"Highest high-severity region is **{label}** ({int(top_val)} incidents ≥3). Prioritize audits and supervision here."
    if title == "Weekly Trend":
        return f"Peak week is **{label}** ({int(top_val)} incidents). Check if it aligns with specific activities or milestones."
    if title == "High Severity by Category":
        return f"Highest high-severity category is **{label}** ({int(top_val)} incidents ≥3). Strengthen controls for this category."
    return f"Top is **{label}** ({int(top_val)}; {top_pct:.1f}%)."

# -----------------------------
# KPIs
sev_num_all = _severity_numeric(filtered_df["severity_level"]) if "severity_level" in filtered_df.columns else pd.Series(dtype=float)
high_sev_count = int((sev_num_all >= 3).sum(skipna=True)) if len(sev_num_all) else 0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Near Misses", len(filtered_df))
col2.metric("High Severity (≥3)", high_sev_count)
col3.metric("Regions Covered", int(filtered_df["region"].nunique()) if "region" in filtered_df.columns else 0)

top_cause = "N/A"
if "action_cause" in filtered_df.columns and not filtered_df.empty:
    vc = filtered_df["action_cause"].value_counts().drop("Unknown", errors="ignore")
    if len(vc) > 0:
        top_cause = str(vc.index[0])
col4.metric("Top Action Cause", top_cause)

# -----------------------------
# PLOTS
st.markdown("---")
st.subheader("📊 Visual Insights (with local insights)")

# ---------- Row 1: Severity + Primary Category ----------
r1c1, r1c2 = st.columns(2)

with r1c1:
    st.markdown("### 1. Severity Level Distribution")
    if "severity_level" in filtered_df.columns and not filtered_df.empty:
        sev_num = _severity_numeric(filtered_df["severity_level"]).dropna().astype(int)
        severity_series = sev_num.value_counts().sort_index()
        fig1 = plot_bar(severity_series, "Severity Levels", "Level", "Count")
        st.pyplot(fig1)
        st.markdown(f"**💡 {generate_plot_insight(severity_series, 'Severity Distribution', filtered_df)}**")
    else:
        st.info("No severity_level data available under current filters.")

with r1c2:
    st.markdown("### 2. Top 10 Primary Categories")
    if "primary_category" in filtered_df.columns and not filtered_df.empty:
        category_series = (
            filtered_df["primary_category"]
            .value_counts()
            .drop("Unknown", errors="ignore")
            .head(10)
        )
        if category_series.empty:
            st.info("No primary_category data available.")
        else:
            fig2 = plot_bar(category_series, "Primary Categories", "Category", "Count")
            st.pyplot(fig2)
            st.markdown(f"**💡 {generate_plot_insight(category_series, 'Top Categories', filtered_df)}**")
    else:
        st.info("No primary_category column available.")

# ---------- Row 2: Region + Monthly Trend ----------
r2c1, r2c2 = st.columns(2)

with r2c1:
    st.markdown("### 3. Region-wise Incidents")
    if "region" in filtered_df.columns and not filtered_df.empty:
        region_series = filtered_df["region"].value_counts()
        fig3 = plot_bar(region_series, "Incidents by Region", "Region", "Count")
        st.pyplot(fig3)
        st.markdown(f"**💡 {generate_plot_insight(region_series, 'Region-wise', filtered_df)}**")
    else:
        st.info("No region data available under current filters.")

with r2c2:
    st.markdown("### 4. Monthly Near Miss Trend")
    if "month" in filtered_df.columns and not filtered_df.empty:
        month_num = pd.to_numeric(filtered_df["month"], errors="coerce")
        month_series = month_num.dropna().astype(int).value_counts().sort_index()
        if month_series.empty:
            st.info("No month data available.")
        else:
            fig4 = plot_bar(month_series, "Monthly Trend", "Month", "Count")
            st.pyplot(fig4)
            st.markdown(f"**💡 {generate_plot_insight(month_series, 'Monthly Trend', filtered_df)}**")
    else:
        st.info("No month column available.")

# ---------- Row 3: Unsafe vs Behavior + Action Cause ----------
r3c1, r3c2 = st.columns(2)

with r3c1:
    st.markdown("### 5. Unsafe Condition vs Behavior Type")
    if "unsafe_condition_or_behavior" in filtered_df.columns and not filtered_df.empty:
        unsafe_series = filtered_df["unsafe_condition_or_behavior"].value_counts()
        fig5 = plot_bar(unsafe_series, "Unsafe vs Behavior", "Type", "Count")
        st.pyplot(fig5)
        st.markdown(f"**💡 {generate_plot_insight(unsafe_series, 'Unsafe Condition vs Behavior', filtered_df)}**")
    else:
        st.info("No unsafe_condition_or_behavior data available.")

with r3c2:
    st.markdown("### 6. Top 10 Action Causes")
    if "action_cause" in filtered_df.columns and not filtered_df.empty:
        cause_series = (
            filtered_df["action_cause"]
            .value_counts()
            .drop("Unknown", errors="ignore")
            .head(10)
        )
        if cause_series.empty:
            st.info("No action_cause data available.")
        else:
            fig6 = plot_bar(cause_series, "Action Causes", "Cause", "Count")
            st.pyplot(fig6)
            st.markdown(f"**🚨 {generate_plot_insight(cause_series, 'Action Causes', filtered_df)}**")
    else:
        st.info("No action_cause column available.")

# ---------- Row 4: Behavior Type + LCV vs Non-LCV ----------
r4c1, r4c2 = st.columns(2)

with r4c1:
    st.markdown("### 7. Behavior Type Distribution")
    if "behavior_type" in filtered_df.columns and not filtered_df.empty:
        behavior_series = filtered_df["behavior_type"].value_counts()
        fig7 = plot_bar(behavior_series, "Behavior Types", "Behavior Type", "Count")
        st.pyplot(fig7)
        st.markdown(f"**💡 {generate_plot_insight(behavior_series, 'Behavior Types', filtered_df)}**")
    else:
        st.info("No behavior_type column available.")

with r4c2:
    st.markdown("### 8. LCV vs Non-LCV Incidents")
    if "is_lcv" in filtered_df.columns and not filtered_df.empty:
        # Handle booleans or string "True"/"False"
        is_lcv = filtered_df["is_lcv"]
        mapped = is_lcv.map({True: "LCV", False: "Non-LCV"})
        mapped = mapped.fillna(is_lcv.astype(str))
        lcv_series = mapped.value_counts()
        fig8 = plot_bar(lcv_series, "LCV Analysis", "Type", "Count")
        st.pyplot(fig8)
        st.markdown(f"**💡 {generate_plot_insight(lcv_series, 'LCV Analysis', filtered_df)}**")
    else:
        st.info("No is_lcv column available.")

# ---------- Extra Row 5: High Severity by Region + Weekly Trend ----------
st.markdown("---")
st.subheader("➕ Additional Insights")

r5c1, r5c2 = st.columns(2)

with r5c1:
    st.markdown("### 9. High Severity (≥3) by Region")
    if "region" in filtered_df.columns and "severity_level" in filtered_df.columns and not filtered_df.empty:
        sev_num = _severity_numeric(filtered_df["severity_level"])
        high_df = filtered_df[sev_num >= 3].copy()
        if high_df.empty:
            st.info("No high-severity incidents (≥3) under current filters.")
        else:
            hs_region = high_df["region"].value_counts()
            fig9 = plot_bar(hs_region, "High Severity by Region", "Region", "Count")
            st.pyplot(fig9)
            st.markdown(f"**💡 {generate_plot_insight(hs_region, 'High Severity by Region', filtered_df)}**")
    else:
        st.info("Need region + severity_level for this plot.")

with r5c2:
    st.markdown("### 10. Weekly Near Miss Trend")
    if "week" in filtered_df.columns and not filtered_df.empty:
        week_num = pd.to_numeric(filtered_df["week"], errors="coerce")
        week_series = week_num.dropna().astype(int).value_counts().sort_index()
        if week_series.empty:
            st.info("No week data available.")
        else:
            fig10 = plot_bar(week_series, "Weekly Trend", "Week", "Count")
            st.pyplot(fig10)
            st.markdown(f"**💡 {generate_plot_insight(week_series, 'Weekly Trend', filtered_df)}**")
    else:
        st.info("No week column available.")

# ---------- Extra Row 6: High Severity by Category ----------
r6c1, r6c2 = st.columns(2)

with r6c1:
    st.markdown("### 11. High Severity (≥3) by Primary Category (Top 10)")
    if "primary_category" in filtered_df.columns and "severity_level" in filtered_df.columns and not filtered_df.empty:
        sev_num = _severity_numeric(filtered_df["severity_level"])
        high_df = filtered_df[sev_num >= 3].copy()
        if high_df.empty:
            st.info("No high-severity incidents (≥3) under current filters.")
        else:
            hs_cat = (
                high_df["primary_category"]
                .value_counts()
                .drop("Unknown", errors="ignore")
                .head(10)
            )
            if hs_cat.empty:
                st.info("No category data for high severity incidents.")
            else:
                fig11 = plot_bar(hs_cat, "High Severity by Category", "Category", "Count")
                st.pyplot(fig11)
                st.markdown(f"**💡 {generate_plot_insight(hs_cat, 'High Severity by Category', filtered_df)}**")
    else:
        st.info("Need primary_category + severity_level for this plot.")

with r6c2:
    st.markdown("### 12. (Reserved)")
    st.info("Add any extra plot you want here (e.g., contractor-wise, shift-wise, etc.).")

# -----------------------------
# CHATBOT (same logic as your current code)
st.markdown("---")
st.markdown("## 💬 Ask about the data")

if "messages" not in st.session_state:
    st.session_state.messages = []

col_mode, col_clear = st.columns([3, 1])
with col_mode:
    st.info(f"**Mode:** {chat_mode}")
with col_clear:
    if st.button("🗑️ Clear Chat"):
        st.session_state.messages = []
        st.rerun()

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# -----------------------------
# LOCAL RULES (Fast) - unchanged
def generate_local_response(question, df_):
    total = len(df_)
    q = question.lower()

    if "action_cause" in df_.columns and any(w in q for w in ["cause", "action cause"]):
        causes = df_["action_cause"].value_counts().drop("Unknown", errors="ignore").head(3)
        if not causes.empty:
            top_cause_ = causes.index[0]
            top_count_ = causes.iloc[0]
            return (
                f"**🚨 Top Causes:**\n• **{top_cause_}** ({top_count_}, {top_count_/max(total,1)*100:.1f}%)\n"
                + "\n".join([f"• {idx}: {val}" for idx, val in causes[1:].items()])
            )

    high_sev_ = 0
    if "severity_level" in df_.columns:
        sev_num = pd.to_numeric(df_["severity_level"], errors="coerce")
        high_sev_ = int((sev_num >= 3).sum(skipna=True))

    return f"**Stats:** {total} incidents, {high_sev_} high-severity. Ask about 'action causes'!"

# -----------------------------
# GEMINI LLM ENGINE - same role/flow, but cleaned prompt-building (no brace issues)
def generate_gemini_response(question, df_):
    try:
        # Use your preferred model name; fallback helps if a name isn't available in your SDK/account
        model_name = "gemini-2.0-flash"
        try:
            model = genai.GenerativeModel(model_name)
        except Exception:
            model = genai.GenerativeModel("gemini-1.5-flash")

        top_action = "N/A"
        if "action_cause" in df_.columns and not df_.empty:
            vc = df_["action_cause"].value_counts().drop("Unknown", errors="ignore")
            if len(vc) > 0:
                top_action = str(vc.index[0])

        high_sev = 0
        if "severity_level" in df_.columns and not df_.empty:
            sev_num = pd.to_numeric(df_["severity_level"], errors="coerce")
            high_sev = int((sev_num >= 3).sum(skipna=True))

        context = (
            "Safety dataset summary:\n"
            f"- Total near-miss incidents: {len(df_)}\n"
            f"- Columns available: {', '.join(df_.columns)}\n"
            f"- Current filters:\n  • Years: {selected_years}\n  • Regions: {selected_regions}\n"
            f"- Top action cause: {top_action}\n"
            f"- High severity incidents (severity >= 3): {high_sev}\n"
        )

        prompt = (
            f"{context}\n\n"
            f"Question:\n{question}\n\n"
            "Answer as a construction safety expert. "
            "Use numbers, trends, and give actionable recommendations."
        )

        response = model.generate_content(prompt)
        return response.text

    except Exception as e:
        return f"❌ Gemini Error: {str(e)}"

# Chat input (same logic)
if prompt := st.chat_input("What causes most accidents? Trends? Regions?..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("🤖 Analyzing..."):
            if chat_mode == "📊 Local Rules (Fast)":
                response = generate_local_response(prompt, st.session_state.filtered_data)
            else:
                if gemini_api_key:
                    response = generate_gemini_response(prompt, st.session_state.filtered_data)
                else:
                    response = "❌ Add `LLM_API=your_gemini_key` to `.env` file"

            st.markdown(response)

    st.session_state.messages.append({"role": "assistant", "content": response})
