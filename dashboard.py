import streamlit as st
import requests
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import time

# ─── CONFIG ───────────────────────────────────────────────────────────────────
BASE_URL = "http://localhost:8000"

st.set_page_config(
    page_title="Experience Intelligence",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── SESSION STATE INIT ────────────────────────────────────────────────────────
if "survey_id" not in st.session_state:
    st.session_state.survey_id = ""
if "current_survey" not in st.session_state:
    st.session_state.current_survey = None
if "page" not in st.session_state:
    st.session_state.page = "Survey Generator"

# ─── STYLES ───────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@300;400;500&display=swap');

/* ── Base ── */
html, body, [class*="css"] {
    font-family: 'Syne', sans-serif;
}
.stApp {
    background: #0a0a0f;
    color: #e8e8f0;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: #0e0e16 !important;
    border-right: 1px solid #1e1e2e;
}
[data-testid="stSidebar"] * {
    font-family: 'Syne', sans-serif !important;
}

/* ── Cards ── */
.card {
    background: #12121c;
    border: 1px solid #1e1e2e;
    border-radius: 12px;
    padding: 20px 24px;
    margin-bottom: 16px;
}
.card-accent {
    background: #12121c;
    border: 1px solid #3d3dff33;
    border-left: 3px solid #3d3dff;
    border-radius: 12px;
    padding: 20px 24px;
    margin-bottom: 16px;
}

/* ── KPI Cards ── */
.kpi-card {
    background: #12121c;
    border: 1px solid #1e1e2e;
    border-radius: 16px;
    padding: 24px;
    text-align: center;
}
.kpi-value {
    font-family: 'Syne', sans-serif;
    font-size: 2.4rem;
    font-weight: 800;
    color: #a78bfa;
    line-height: 1;
}
.kpi-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    color: #6b6b80;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-top: 8px;
}

/* ── Badges ── */
.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    font-weight: 500;
    letter-spacing: 0.05em;
}
.badge-high   { background: #3d0f0f; color: #f87171; border: 1px solid #f8717133; }
.badge-medium { background: #2d1f05; color: #fbbf24; border: 1px solid #fbbf2433; }
.badge-low    { background: #0d2d14; color: #4ade80; border: 1px solid #4ade8033; }
.badge-pos    { background: #0d2d14; color: #4ade80; border: 1px solid #4ade8033; }
.badge-neg    { background: #3d0f0f; color: #f87171; border: 1px solid #f8717133; }
.badge-neu    { background: #1a1a2e; color: #a78bfa; border: 1px solid #a78bfa33; }
.badge-dept   { background: #0f1a2e; color: #60a5fa; border: 1px solid #60a5fa33; }
.badge-type   { background: #1a1a2e; color: #c084fc; border: 1px solid #c084fc33; }

/* ── Section headings ── */
.section-title {
    font-family: 'Syne', sans-serif;
    font-size: 0.65rem;
    font-weight: 600;
    color: #4b4b60;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    margin-bottom: 14px;
    padding-bottom: 8px;
    border-bottom: 1px solid #1e1e2e;
}

/* ── Page title ── */
.page-title {
    font-size: 2rem;
    font-weight: 800;
    color: #e8e8f0;
    margin-bottom: 4px;
}
.page-subtitle {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    color: #4b4b60;
    margin-bottom: 28px;
}

/* ── Survey ID pill ── */
.survey-pill {
    display: inline-block;
    background: #1a0a2e;
    border: 1px solid #6d28d9;
    color: #a78bfa;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    padding: 4px 12px;
    border-radius: 20px;
}

/* ── Inputs ── */
.stTextInput input, .stTextArea textarea, .stSelectbox select {
    background: #12121c !important;
    border: 1px solid #2a2a3e !important;
    color: #e8e8f0 !important;
    border-radius: 8px !important;
    font-family: 'JetBrains Mono', monospace !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: #6d28d9 !important;
    box-shadow: 0 0 0 2px #6d28d920 !important;
}

/* ── Buttons ── */
.stButton > button {
    background: #3d3dff;
    color: white;
    border: none;
    border-radius: 8px;
    font-family: 'Syne', sans-serif;
    font-weight: 600;
    font-size: 0.85rem;
    padding: 10px 24px;
    transition: all 0.2s;
}
.stButton > button:hover {
    background: #5555ff;
    transform: translateY(-1px);
    box-shadow: 0 4px 20px #3d3dff44;
}

/* ── Expander ── */
.streamlit-expanderHeader {
    background: #12121c !important;
    border: 1px solid #1e1e2e !important;
    border-radius: 8px !important;
    font-family: 'Syne', sans-serif !important;
}

/* ── Progress bar ── */
.stProgress > div > div {
    background: #a78bfa !important;
}

/* ── Dataframe ── */
.stDataFrame {
    border: 1px solid #1e1e2e;
    border-radius: 8px;
}

/* ── Alerts ── */
.stSuccess { background: #0d2d14 !important; border-color: #4ade80 !important; }
.stError   { background: #3d0f0f !important; border-color: #f87171 !important; }
.stInfo    { background: #0f1a2e !important; border-color: #60a5fa !important; }
.stWarning { background: #2d1f05 !important; border-color: #fbbf24 !important; }

/* ── Plotly chart backgrounds ── */
.js-plotly-plot { border-radius: 12px; overflow: hidden; }

/* ── Divider ── */
hr { border-color: #1e1e2e !important; }

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #0a0a0f; }
::-webkit-scrollbar-thumb { background: #2a2a3e; border-radius: 3px; }
</style>
""", unsafe_allow_html=True)

# ─── HELPERS ──────────────────────────────────────────────────────────────────
def api_post(endpoint, payload):
    try:
        r = requests.post(f"{BASE_URL}{endpoint}", json=payload, timeout=60)
        return r.json()
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot connect to backend. Is FastAPI running on port 8000?"}
    except Exception as e:
        return {"error": str(e)}

def api_get(endpoint):
    try:
        r = requests.get(f"{BASE_URL}{endpoint}", timeout=60)
        return r.json()
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot connect to backend. Is FastAPI running on port 8000?"}
    except Exception as e:
        return {"error": str(e)}

def badge(text, kind="neu"):
    return f'<span class="badge badge-{kind}">{text}</span>'

def sentiment_badge(s):
    if s == "positive": return badge("● positive", "pos")
    if s == "negative": return badge("● negative", "neg")
    return badge("● neutral", "neu")

def priority_badge(p):
    p = str(p).lower()
    if p == "high":   return badge("↑ HIGH", "high")
    if p == "medium": return badge("→ MED",  "medium")
    return badge("↓ LOW", "low")

CHART_THEME = dict(
    paper_bgcolor="#0a0a0f",
    plot_bgcolor="#0a0a0f",
    font=dict(family="Syne, sans-serif", color="#9090a8"),
    margin=dict(t=40, b=20, l=20, r=20),
)

def pie_chart(labels, values, title):
    colors = ["#a78bfa", "#60a5fa", "#f87171", "#4ade80", "#fbbf24", "#f472b6"]
    fig = go.Figure(go.Pie(
        labels=labels, values=values,
        hole=0.55,
        marker=dict(colors=colors[:len(labels)], line=dict(color="#0a0a0f", width=2)),
        textfont=dict(family="JetBrains Mono", size=11),
    ))
    fig.update_layout(title=dict(text=title, font=dict(size=13, color="#e8e8f0")), **CHART_THEME,
                      legend=dict(font=dict(size=11)))
    return fig

def bar_chart(x, y, title, color="#a78bfa", horizontal=False):
    if horizontal:
        fig = go.Figure(go.Bar(x=y, y=x, orientation="h",
                               marker=dict(color=color, opacity=0.85,
                                           line=dict(color="#0a0a0f", width=1))))
    else:
        fig = go.Figure(go.Bar(x=x, y=y,
                               marker=dict(color=color, opacity=0.85,
                                           line=dict(color="#0a0a0f", width=1))))
    fig.update_layout(title=dict(text=title, font=dict(size=13, color="#e8e8f0")), **CHART_THEME,
                      bargap=0.3)
    fig.update_xaxes(showgrid=False, color="#4b4b60")
    fig.update_yaxes(showgrid=True, gridcolor="#1e1e2e", color="#4b4b60")
    return fig

def show_error(data):
    # Depending on the endpoint, `data` might be a list (like from a direct DB fetch occasionally)
    if isinstance(data, list):
        return False
        
    if "error" in data:
        st.error(f"⚠ {data['error']}")
        return True
    if data.get("status") == "error":
        st.error(f"⚠ {data.get('message', 'Unknown error')}")
        return True
    if "detail" in data:
        st.error(f"⚠ API Error: {data['detail']}")
        return True
    return False

def survey_id_input(label="Survey ID", key="sid_input"):
    default = st.session_state.survey_id
    val = st.text_input(label, value=default, key=key,
                        placeholder="e.g. yelp_dataset_survey or ObjectId string",
                        help="Use 'yelp_dataset_survey' if you loaded Yelp data")
    if val:
        st.session_state.survey_id = val
    return val

# ─── SIDEBAR ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='padding: 20px 0 28px 0;'>
        <div style='font-size:1.5rem;font-weight:800;color:#e8e8f0;letter-spacing:-0.02em;'>◈ ExperienceIQ</div>
        <div style='font-family:"JetBrains Mono",monospace;font-size:0.65rem;color:#4b4b60;margin-top:4px;letter-spacing:0.1em;'>AGENTIC INTELLIGENCE SYSTEM</div>
    </div>
    """, unsafe_allow_html=True)

    pages = [
        "◎  Survey Generator",
        "◉  Submit Responses",
        "◈  Run Analysis",
        "▣  Insights Dashboard",
        "◆  Action Recommendations",
        "◌  Patterns & Memory",
        "⬡  Full Cycle Runner",
    ]
    selected = st.radio("", pages, label_visibility="collapsed")
    page = selected.split("  ", 1)[1]

    st.markdown("<hr>", unsafe_allow_html=True)

    if st.session_state.survey_id:
        st.markdown(f"""
        <div style='margin-bottom:8px;'>
            <div style='font-family:"JetBrains Mono",monospace;font-size:0.62rem;color:#4b4b60;letter-spacing:0.1em;margin-bottom:6px;'>ACTIVE SURVEY</div>
            <span class='survey-pill'>{st.session_state.survey_id[:28]}{"…" if len(st.session_state.survey_id) > 28 else ""}</span>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown('<div style=\'font-family:"JetBrains Mono",monospace;font-size:0.62rem;color:#4b4b60;\'>No survey selected</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    try:
        r = requests.get(f"{BASE_URL}/", timeout=3)
        st.markdown('<div style=\'font-family:"JetBrains Mono",monospace;font-size:0.65rem;color:#4ade80;\'>● backend connected</div>', unsafe_allow_html=True)
    except:
        st.markdown('<div style=\'font-family:"JetBrains Mono",monospace;font-size:0.65rem;color:#f87171;\'>● backend offline</div>', unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — SURVEY GENERATOR
# ══════════════════════════════════════════════════════════════════════════════
if page == "Survey Generator":
    st.markdown('<div class="page-title">Survey Generator</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">// gemini-powered contextual survey generation with memory injection</div>', unsafe_allow_html=True)

    col1, col2 = st.columns([2, 1])

    with col1:
        business_context = st.text_area(
            "Business Context",
            placeholder="e.g. Restaurant chain experiencing delivery delays and customer complaints about food quality...",
            height=120,
            help="Describe your business and what you want to learn from customers"
        )

    with col2:
        survey_type = st.selectbox(
            "Survey Type",
            ["customer_feedback", "product_feedback", "support_feedback", "employee_feedback"],
        )
        st.markdown("<br>", unsafe_allow_html=True)
        generate_btn = st.button("◈ Generate Survey", use_container_width=True)

    if generate_btn:
        if not business_context.strip():
            st.warning("Please enter a business context.")
        else:
            with st.spinner("Gemini agent generating survey..."):
                data = api_post("/api/survey/generate", {
                    "business_context": business_context,
                    "survey_type": survey_type
                })

            if not show_error(data):
                survey = data.get("survey", {})
                sid = survey.get("survey_id", "")
                st.session_state.survey_id = sid
                st.session_state.current_survey = survey
                st.success(f"Survey generated — ID: `{sid}`")

                st.markdown(f"""
                <div class="card-accent">
                    <div style='font-size:1.1rem;font-weight:700;color:#e8e8f0;margin-bottom:6px;'>{survey.get('title','Untitled Survey')}</div>
                    <div style='font-family:"JetBrains Mono",monospace;font-size:0.75rem;color:#6b6b80;'>{survey.get('description','')}</div>
                </div>
                """, unsafe_allow_html=True)

                questions = survey.get("questions", [])
                st.markdown(f'<div class="section-title">{len(questions)} questions generated</div>', unsafe_allow_html=True)

                for i, q in enumerate(questions, 1):
                    qtype = q.get("type", "text")
                    type_color = {"rating": "type", "text": "neu", "multiple_choice": "dept"}.get(qtype, "neu")
                    st.markdown(f"""
                    <div class="card">
                        <div style='display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:10px;'>
                            <div style='font-family:"JetBrains Mono",monospace;font-size:0.65rem;color:#4b4b60;'>Q{i:02d}</div>
                            {badge(qtype, type_color)}
                        </div>
                        <div style='font-size:0.95rem;color:#e8e8f0;font-weight:600;'>{q.get('question','')}</div>
                        {"<div style='margin-top:10px;display:flex;gap:8px;flex-wrap:wrap;'>" + "".join([f"<span style='background:#1a1a2e;border:1px solid #2a2a3e;padding:3px 10px;border-radius:6px;font-size:0.72rem;color:#9090a8;font-family:JetBrains Mono,monospace;'>{o}</span>" for o in q.get('options',[])]) + "</div>" if q.get('options') else ""}
                    </div>
                    """, unsafe_allow_html=True)

                ctx = survey.get("context_used", [])
                if ctx:
                    st.markdown(f'<div class="section-title">memory context injected</div>', unsafe_allow_html=True)
                    for c in ctx:
                        st.markdown(f'<div style=\'font-family:"JetBrains Mono",monospace;font-size:0.72rem;color:#4b4b60;padding:4px 0;\'>→ {c}</div>', unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 2 — SUBMIT RESPONSES
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Submit Responses":
    st.markdown('<div class="page-title">Submit Responses</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">// submit real responses against a survey ID</div>', unsafe_allow_html=True)

    sid = survey_id_input("Survey ID", key="submit_sid")
    user_id = st.text_input("User ID (optional)", placeholder="user_001")

    survey = st.session_state.current_survey
    answers = []

    if survey and survey.get("survey_id") == sid:
        st.markdown(f'<div class="card-accent"><b>{survey.get("title")}</b><br><span style=\'font-family:"JetBrains Mono",monospace;font-size:0.72rem;color:#6b6b80;\'>{survey.get("description","")}</span></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title">answer the questions below</div>', unsafe_allow_html=True)

        for q in survey.get("questions", []):
            qid = q.get("id", "q1")
            qtype = q.get("type", "text")
            qtext = q.get("question", "")
            st.markdown(f'<div style=\'font-size:0.9rem;font-weight:600;color:#e8e8f0;margin:16px 0 6px 0;\'>{qtext}</div>', unsafe_allow_html=True)

            if qtype == "rating":
                val = st.slider("", 1, 5, 3, key=f"ans_{qid}")
                answers.append({"question_id": qid, "type": "rating", "value": val})
            elif qtype == "multiple_choice":
                opts = q.get("options", ["Option A", "Option B"])
                val = st.radio("", opts, key=f"ans_{qid}", label_visibility="collapsed")
                answers.append({"question_id": qid, "type": "multiple_choice", "value": val})
            else:
                val = st.text_area("", key=f"ans_{qid}", placeholder="Your answer...", label_visibility="collapsed")
                answers.append({"question_id": qid, "type": "text", "value": val})
    else:
        st.info("ℹ Generate a survey first (or enter a valid survey ID). For Yelp data use: `yelp_dataset_survey`")

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("◉ Submit Response", use_container_width=False):
        if not sid:
            st.warning("Enter a Survey ID first.")
        else:
            payload = {"survey_id": sid, "answers": answers}
            if user_id:
                payload["user_id"] = user_id
            data = api_post("/api/response/submit", payload)
            if not show_error(data):
                st.success(f"Response submitted — ID: `{data.get('response_id','')}`")

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 3 — RUN ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Run Analysis":
    st.markdown('<div class="page-title">Run Analysis</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">// triggers NLP → K-Means clustering → priority scoring → Groq action generation</div>', unsafe_allow_html=True)

    sid = survey_id_input("Survey ID to Analyse", key="analysis_sid")

    st.markdown("""
    <div class="card">
        <div class="section-title">pipeline steps</div>
        <div style='display:flex;flex-direction:column;gap:8px;font-family:"JetBrains Mono",monospace;font-size:0.78rem;color:#6b6b80;'>
            <div>01 → load responses from MongoDB</div>
            <div>02 → NLTK text preprocessing + stopword removal</div>
            <div>03 → TextBlob sentiment analysis per response</div>
            <div>04 → TF-IDF vectorization</div>
            <div>05 → K-Means clustering into issue themes</div>
            <div>06 → priority score = (frequency × 0.6) + (neg_sentiment × 0.4)</div>
            <div>07 → Groq LLaMA-3 action recommendations</div>
            <div>08 → store insights + patterns to MongoDB</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("◈ Run Full Analysis", use_container_width=False):
        if not sid:
            st.warning("Enter a Survey ID.")
        else:
            prog = st.progress(0)
            status = st.empty()
            steps = [
                (15, "Loading responses from MongoDB..."),
                (30, "Running NLP preprocessing..."),
                (50, "Clustering with K-Means..."),
                (70, "Calculating priority scores..."),
                (85, "Generating action recommendations via Groq..."),
                (95, "Saving to memory layer..."),
            ]
            for pct, msg in steps:
                status.markdown(f'<div style=\'font-family:"JetBrains Mono",monospace;font-size:0.78rem;color:#a78bfa;\'>→ {msg}</div>', unsafe_allow_html=True)
                prog.progress(pct)
                time.sleep(0.4)

            data = api_post("/api/analysis/run", {"survey_id": sid})
            prog.progress(100)
            status.empty()

            if not show_error(data):
                raw_insights = data.get("insights", {})
                if isinstance(raw_insights, list):
                    insights_data = {"insights": raw_insights, "total_responses": len(raw_insights), "overall_sentiment": 0.5}
                    insight_list = raw_insights
                else:
                    insights_data = raw_insights if raw_insights else {}
                    insight_list = insights_data.get("insights", []) if isinstance(insights_data, dict) else []

                actions = data.get("actions", [])

                st.success("Analysis complete!")

                c1, c2, c3, c4 = st.columns(4)
                
                total_resp = insights_data.get("total_responses", 0) if isinstance(insights_data, dict) else 0
                avg_sent = insights_data.get("overall_sentiment", 0) if isinstance(insights_data, dict) else 0
                
                metrics = [
                    (c1, total_resp, "RESPONSES"),
                    (c2, len(insight_list), "CLUSTERS FOUND"),
                    (c3, len(actions), "ACTIONS GENERATED"),
                    (c4, f"{avg_sent * 100:.0f}%", "AVG SENTIMENT"),
                ]
                for col, val, label in metrics:
                    with col:
                        st.markdown(f'<div class="kpi-card"><div class="kpi-value">{val}</div><div class="kpi-label">{label}</div></div>', unsafe_allow_html=True)

                if insight_list:
                    st.markdown("<br>", unsafe_allow_html=True)
                    st.markdown('<div class="section-title">top clusters detected</div>', unsafe_allow_html=True)
                    for ins in sorted(insight_list, key=lambda x: x.get("priority_score", 0), reverse=True)[:5]:
                        st.markdown(f"""
                        <div class="card">
                            <div style='display:flex;justify-content:space-between;align-items:center;'>
                                <div style='font-weight:600;color:#e8e8f0;'>{ins.get('issue_theme','')}</div>
                                <div style='display:flex;gap:8px;'>
                                    {priority_badge(ins.get('priority','medium'))}
                                    {sentiment_badge(ins.get('sentiment','neutral'))}
                                    {badge(ins.get('department',''), 'dept')}
                                </div>
                            </div>
                            <div style='font-family:"JetBrains Mono",monospace;font-size:0.72rem;color:#4b4b60;margin-top:6px;'>
                                frequency: {ins.get('frequency',0)} · priority score: {ins.get('priority_score',0):.3f} · category: {ins.get('category','')}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 4 — INSIGHTS DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Insights Dashboard":
    st.markdown('<div class="page-title">Insights Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">// live data from MongoDB via insight extraction agent</div>', unsafe_allow_html=True)

    col_sid, col_btn = st.columns([3, 1])
    with col_sid:
        sid = survey_id_input("Survey ID", key="dash_sid")
    with col_btn:
        st.markdown("<br>", unsafe_allow_html=True)
        load_btn = st.button("▣ Load Dashboard", use_container_width=True)

    if load_btn or (sid and st.session_state.get("auto_dash")):
        if not sid:
            st.warning("Enter a Survey ID.")
        else:
            with st.spinner("Fetching dashboard data from backend..."):
                data = api_get(f"/api/dashboard/{sid}")

            if not show_error(data):
                d = data.get("dashboard", {})

                # ── KPI Row ──
                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown('<div class="section-title">key metrics</div>', unsafe_allow_html=True)
                k1, k2, k3, k4 = st.columns(4)
                kpis = [
                    (k1, d.get("total_responses", 0), "TOTAL RESPONSES"),
                    (k2, f"{d.get('overall_sentiment', 0)*100:.1f}%", "SENTIMENT SCORE"),
                    (k3, f"{d.get('avg_rating') or 0:.1f} ★", "AVG RATING"),
                    (k4, len(d.get("top_issues", [])), "PRIORITY ISSUES"),
                ]
                for col, val, label in kpis:
                    with col:
                        st.markdown(f'<div class="kpi-card"><div class="kpi-value">{val}</div><div class="kpi-label">{label}</div></div>', unsafe_allow_html=True)

                st.markdown("<br>", unsafe_allow_html=True)

                # ── Charts Row ──
                c1, c2 = st.columns(2)

                with c1:
                    sd = d.get("sentiment_distribution", {})
                    if sd:
                        fig = pie_chart(list(sd.keys()), list(sd.values()), "Sentiment Distribution")
                        st.plotly_chart(fig, use_container_width=True)

                with c2:
                    cat = d.get("category_distribution", {})
                    if cat:
                        fig = bar_chart(list(cat.keys()), list(cat.values()), "Issues by Category", color="#60a5fa")
                        st.plotly_chart(fig, use_container_width=True)

                # ── Department chart ──
                dept = d.get("department_distribution", {})
                if dept:
                    fig = bar_chart(
                        list(dept.keys()), list(dept.values()),
                        "Issues by Department", color="#a78bfa", horizontal=True
                    )
                    st.plotly_chart(fig, use_container_width=True)

                # ── Top Issues Table ──
                top = d.get("top_issues", [])
                if top:
                    st.markdown('<div class="section-title">priority issues</div>', unsafe_allow_html=True)
                    for issue in top:
                        score = issue.get("priority_score", 0)
                        st.markdown(f"""
                        <div class="card">
                            <div style='display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:10px;'>
                                <div>
                                    <div style='font-weight:700;color:#e8e8f0;font-size:0.95rem;'>{issue.get('issue_theme','')}</div>
                                    <div style='font-family:"JetBrains Mono",monospace;font-size:0.68rem;color:#4b4b60;margin-top:4px;'>
                                        freq: {issue.get('frequency',0)} · score: {score:.3f}
                                    </div>
                                </div>
                                <div style='display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end;'>
                                    {badge(issue.get('category',''), 'type')}
                                    {sentiment_badge(issue.get('sentiment','neutral'))}
                                    {badge(issue.get('department',''), 'dept')}
                                </div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        # Fix progress bar out of bounds error
                        progress_val = min(max(score / 100.0, 0.0), 1.0)
                        st.progress(progress_val)

                        samples = issue.get("sample_responses", [])
                        if samples:
                            with st.expander("Sample responses"):
                                for s in samples:
                                    st.markdown(f'<div style=\'font-family:"JetBrains Mono",monospace;font-size:0.72rem;color:#9090a8;padding:6px 0;border-bottom:1px solid #1e1e2e;\'>{s}</div>', unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 5 — ACTION RECOMMENDATIONS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Action Recommendations":
    st.markdown('<div class="page-title">Action Recommendations</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">// groq llama-3 powered corrective actions routed to departments</div>', unsafe_allow_html=True)

    col_sid, col_btn = st.columns([3, 1])
    with col_sid:
        sid = survey_id_input("Survey ID", key="actions_sid")
    with col_btn:
        st.markdown("<br>", unsafe_allow_html=True)
        load_btn = st.button("◆ Load Actions", use_container_width=True)

    if load_btn:
        if not sid:
            st.warning("Enter a Survey ID.")
        else:
            with st.spinner("Fetching actions from Groq agent..."):
                data = api_get(f"/api/actions/{sid}")

            if not show_error(data):
                actions = data.get("actions", [])

                if not actions:
                    st.info("No actions found. Run analysis first.")
                else:
                    st.markdown(f'<div class="section-title">{len(actions)} action recommendations</div>', unsafe_allow_html=True)

                    # group by department
                    by_dept = {}
                    for a in actions:
                        dept = a.get("department", "General")
                        by_dept.setdefault(dept, []).append(a)

                    for dept, dept_actions in by_dept.items():
                        st.markdown(f'<div style=\'font-size:0.85rem;font-weight:700;color:#60a5fa;margin:20px 0 10px 0;\'>{badge(dept, "dept")} &nbsp; {dept}</div>', unsafe_allow_html=True)

                        for a in dept_actions:
                            pri = a.get("priority", "medium")
                            jira = a.get("jira_ticket", "")

                            header = f"{'🔴' if pri=='high' else '🟡' if pri=='medium' else '🟢'} {a.get('insight_id','Action')[:20]}..."

                            with st.expander(header):
                                c1, c2 = st.columns([3, 1])
                                with c1:
                                    st.markdown(f'<div class="section-title">root cause</div>', unsafe_allow_html=True)
                                    st.markdown(f'<div style=\'font-size:0.88rem;color:#e8e8f0;\'>{a.get("root_cause","")}</div>', unsafe_allow_html=True)

                                    st.markdown(f'<div class="section-title" style="margin-top:16px;">recommendations</div>', unsafe_allow_html=True)
                                    for rec in a.get("recommendations", []):
                                        st.markdown(f'<div style=\'font-family:"JetBrains Mono",monospace;font-size:0.78rem;color:#9090a8;padding:4px 0;\'>→ {rec}</div>', unsafe_allow_html=True)

                                with c2:
                                    st.markdown(f"""
                                    <div style='display:flex;flex-direction:column;gap:10px;'>
                                        <div>{priority_badge(pri)}</div>
                                        <div style='font-family:"JetBrains Mono",monospace;font-size:0.68rem;color:#4b4b60;'>
                                            <div style='color:#6b6b80;margin-bottom:2px;'>TIMELINE</div>
                                            {a.get('timeline','—')}
                                        </div>
                                        <div style='font-family:"JetBrains Mono",monospace;font-size:0.68rem;color:#4b4b60;'>
                                            <div style='color:#6b6b80;margin-bottom:2px;'>IMPACT</div>
                                            {a.get('expected_impact','—')}
                                        </div>
                                        {"<div>" + badge(jira, 'dept') + "</div>" if jira and "failed" not in str(jira).lower() and "not configured" not in str(jira).lower() else ""}
                                    </div>
                                    """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 6 — PATTERNS & MEMORY
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Patterns & Memory":
    st.markdown('<div class="page-title">Patterns & Memory</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">// MongoDB persistent memory layer — recurring issues the system has learned</div>', unsafe_allow_html=True)

    c1, c2 = st.columns(2)

    with c1:
        if st.button("◌ Load Recurring Patterns", use_container_width=True):
            with st.spinner("Querying MongoDB patterns collection..."):
                data = api_get("/api/patterns/recurring")

            if not show_error(data):
                patterns = data.get("patterns", [])
                st.markdown(f'<div class="section-title">{len(patterns)} recurring patterns in memory</div>', unsafe_allow_html=True)

                if patterns:
                    rows = []
                    for p in patterns:
                        # patterns from MongoDB aggregation — _id is the issue theme
                        rows.append({
                            "Issue Theme": p.get("_id", p.get("issue_theme", "")),
                            "Category": p.get("category", ""),
                            "Frequency": p.get("frequency", p.get("count", 0)),
                            "Avg Sentiment": round(p.get("avg_sentiment", p.get("sentiment_score", 0)), 3),
                            "Department": p.get("department", ""),
                            "Priority": round(p.get("priority_score", 0), 3),
                        })
                    df = pd.DataFrame(rows)
                    st.dataframe(df, use_container_width=True, hide_index=True)
                else:
                    st.info("No patterns yet. Run analysis on a survey first to populate memory.")

    with c2:
        limit = st.number_input("History limit", min_value=5, max_value=200, value=20, step=5)
        if st.button("◌ Load Historical Insights", use_container_width=True):
            with st.spinner("Fetching historical insights from MongoDB..."):
                data = api_get(f"/api/history/insights?limit={limit}")

            if not show_error(data):
                insights = data.get("insights", [])
                st.markdown(f'<div class="section-title">{len(insights)} historical insights</div>', unsafe_allow_html=True)

                if insights:
                    rows = []
                    for ins in insights:
                        rows.append({
                            "Theme": ins.get("issue_theme", ""),
                            "Category": ins.get("category", ""),
                            "Freq": ins.get("frequency", 0),
                            "Sentiment": ins.get("sentiment", ""),
                            "Dept": ins.get("department", ""),
                            "Priority": round(ins.get("priority_score", 0), 3),
                        })
                    df = pd.DataFrame(rows)
                    st.dataframe(df, use_container_width=True, hide_index=True)
                else:
                    st.info("No historical insights found.")

    # ── Trend chart if enough data ──
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("◌ Show Category Trend", use_container_width=False):
        data = api_get(f"/api/history/insights?limit=100")
        if not show_error(data):
            insights = data.get("insights", [])
            if insights:
                cat_counts = {}
                for ins in insights:
                    cat = ins.get("category", "General")
                    cat_counts[cat] = cat_counts.get(cat, 0) + ins.get("frequency", 1)

                fig = pie_chart(list(cat_counts.keys()), list(cat_counts.values()), "Historical Category Distribution")
                st.plotly_chart(fig, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 7 — FULL CYCLE RUNNER
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Full Cycle Runner":
    st.markdown('<div class="page-title">Full Cycle Runner</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">// end-to-end: generate → analyse → recommend → learn → adapt</div>', unsafe_allow_html=True)

    st.markdown("""
    <div class="card">
        <div class="section-title">intelligence loop</div>
        <div style='font-family:"JetBrains Mono",monospace;font-size:0.78rem;color:#6b6b80;line-height:2;'>
            [Survey Agent] → Gemini generates contextual questions<br>
            [Insight Agent] → NLP + K-Means extracts clustered issues<br>
            [Action Agent] → Groq reasons corrective actions<br>
            [Memory Layer] → MongoDB stores patterns for next cycle<br>
            [Adaptive Loop] → Next survey inherits learned context
        </div>
    </div>
    """, unsafe_allow_html=True)

    business_context = st.text_area(
        "Business Context for Full Cycle",
        placeholder="e.g. E-commerce platform with shipping and payment issues...",
        height=100
    )

    if st.button("⬡ Launch Full Intelligence Cycle", use_container_width=False):
        if not business_context.strip():
            st.warning("Enter a business context.")
        else:
            steps_ui = [
                "Survey Agent initializing...",
                "Gemini generating contextual survey...",
                "Survey stored in MongoDB...",
                "Insight Agent ready...",
                "Waiting for response pipeline...",
                "Memory patterns updated...",
                "Adaptive context stored for next cycle...",
            ]

            prog = st.progress(0)
            status_box = st.empty()

            with st.spinner("Running full intelligence cycle..."):
                for i, msg in enumerate(steps_ui[:3]):
                    status_box.markdown(f'<div class="card-accent"><span style=\'font-family:"JetBrains Mono",monospace;font-size:0.78rem;color:#a78bfa;\'>→ {msg}</span></div>', unsafe_allow_html=True)
                    prog.progress(int((i + 1) / len(steps_ui) * 60))
                    time.sleep(0.5)

                data = api_post("/api/cycle/run", {"business_context": business_context, "survey_type": "customer_feedback"})

                for i, msg in enumerate(steps_ui[3:], 3):
                    status_box.markdown(f'<div class="card-accent"><span style=\'font-family:"JetBrains Mono",monospace;font-size:0.78rem;color:#a78bfa;\'>→ {msg}</span></div>', unsafe_allow_html=True)
                    prog.progress(int((i + 1) / len(steps_ui) * 100))
                    time.sleep(0.4)

            prog.progress(100)
            status_box.empty()

            if not show_error(data):
                survey = data.get("survey", data.get("survey_data", {}))
                sid = survey.get("survey_id", "") if survey else ""
                if sid:
                    st.session_state.survey_id = sid

                st.success(f"Cycle complete! Survey ID: `{sid}`")

                c1, c2, c3 = st.columns(3)
                with c1:
                    st.markdown('<div class="kpi-card"><div class="kpi-value" style="color:#4ade80;">✓</div><div class="kpi-label">SURVEY GENERATED</div></div>', unsafe_allow_html=True)
                with c2:
                    st.markdown('<div class="kpi-card"><div class="kpi-value" style="color:#4ade80;">✓</div><div class="kpi-label">MEMORY UPDATED</div></div>', unsafe_allow_html=True)
                with c3:
                    st.markdown('<div class="kpi-card"><div class="kpi-value" style="color:#4ade80;">✓</div><div class="kpi-label">ADAPTIVE LOOP READY</div></div>', unsafe_allow_html=True)

                if survey:
                    st.markdown("<br>", unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class="card-accent">
                        <div style='font-size:1rem;font-weight:700;color:#e8e8f0;margin-bottom:6px;'>{survey.get('title','')}</div>
                        <div style='font-family:"JetBrains Mono",monospace;font-size:0.72rem;color:#6b6b80;'>{survey.get('description','')}</div>
                    </div>
                    """, unsafe_allow_html=True)

                    qs = survey.get("questions", [])
                    if qs:
                        st.markdown(f'<div class="section-title">{len(qs)} questions in this cycle</div>', unsafe_allow_html=True)
                        for i, q in enumerate(qs, 1):
                            st.markdown(f'<div style=\'font-family:"JetBrains Mono",monospace;font-size:0.78rem;color:#9090a8;padding:6px 0;border-bottom:1px solid #1e1e2e;\'>Q{i:02d} · {q.get("type","").upper()} · {q.get("question","")}</div>', unsafe_allow_html=True)

                st.markdown(f'<div style=\'font-family:"JetBrains Mono",monospace;font-size:0.75rem;color:#4b4b60;margin-top:20px;\'>→ next step: {data.get("next_steps","Submit responses and run analysis")}</div>', unsafe_allow_html=True)
