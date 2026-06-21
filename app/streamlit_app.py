"""
streamlit_app.py
----------------
K-Drama Analytics Dashboard — "What Makes a Drama a Hit?"
A premium, Netflix-style dark dashboard built on the generated dataset.

Run:
    streamlit run app/streamlit_app.py

Requires: streamlit, plotly, pandas, numpy
"""

import os

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# --------------------------------------------------------------------------
# Paths / page config
# --------------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
CSV_PATH = os.path.join(ROOT, "data", "kdramas.csv")

st.set_page_config(
    page_title="K-Drama Analytics | What Makes a Hit?",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------------------------------
# Palette + global CSS (Netflix aesthetic)
# --------------------------------------------------------------------------
RED, GOLD, BG, PANEL, TEXT, MUTED = "#E50914", "#F5C518", "#0b0b0f", "#16161d", "#f5f5f5", "#9aa0a6"
SEQ = ["#E50914", "#F5C518", "#22d3ee", "#a78bfa", "#34d399", "#fb7185", "#f59e0b", "#60a5fa"]

st.markdown(f"""
<style>
.stApp {{ background: {BG}; }}
#MainMenu, footer {{ visibility: hidden; }}
.block-container {{ padding-top: 1.5rem; }}
h1, h2, h3 {{ letter-spacing: .3px; }}
.hero {{
    background: linear-gradient(110deg, #1a0205 0%, #0b0b0f 55%);
    border: 1px solid #2a2a33; border-radius: 16px;
    padding: 26px 32px; margin-bottom: 18px;
}}
.hero h1 {{ margin: 0; font-size: 2.2rem; }}
.hero .accent {{ color: {RED}; }}
.hero p {{ color: {MUTED}; margin: 6px 0 0; }}
.kpi {{
    background: {PANEL}; border: 1px solid #2a2a33; border-left: 4px solid {RED};
    border-radius: 12px; padding: 16px 18px;
}}
.kpi .label {{ color: {MUTED}; font-size: .78rem; text-transform: uppercase; letter-spacing: .6px; }}
.kpi .value {{ color: {TEXT}; font-size: 1.7rem; font-weight: 800; }}
.card {{
    background: {PANEL}; border: 1px solid #2a2a33; border-radius: 14px;
    padding: 14px 16px; height: 100%;
}}
.card .poster {{
    height: 120px; border-radius: 10px; display: flex; align-items: center;
    justify-content: center; font-size: 2.4rem; margin-bottom: 10px;
}}
.card .title {{ font-weight: 700; font-size: 1rem; color: {TEXT}; }}
.card .meta {{ color: {MUTED}; font-size: .8rem; margin-top: 2px; }}
.badge {{ background: {RED}; color: white; padding: 2px 8px; border-radius: 6px;
         font-size: .72rem; font-weight: 700; }}
.badge.gold {{ background: {GOLD}; color: #111; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; }}
.stTabs [data-baseweb="tab"] {{ background: {PANEL}; border-radius: 8px 8px 0 0; }}
</style>
""", unsafe_allow_html=True)

# Emoji "poster" per genre — playful stand-in for real artwork.
GENRE_EMOJI = {
    "Romance": "💗", "Romantic Comedy": "💞", "Melodrama": "🎭", "Thriller": "🔪",
    "Crime": "🕵️", "Fantasy": "✨", "Historical": "🏯", "Medical": "🩺",
    "Legal": "⚖️", "Action": "💥", "Mystery": "🔍", "Slice of Life": "🍵",
    "Comedy": "😂", "Horror": "👻", "Sci-Fi": "🛸", "Family": "👨‍👩‍👧",
    "Coming-of-Age": "🌱", "Revenge": "🗡️", "Workplace": "💼", "Zombie": "🧟",
}
POSTER_GRAD = {
    "Romance": "#7f1d1d,#1a0205", "Fantasy": "#3b0764,#0b0b0f", "Thriller": "#111827,#000",
    "Crime": "#1f2937,#000", "Medical": "#064e3b,#0b0b0f", "Comedy": "#78350f,#0b0b0f",
}


# --------------------------------------------------------------------------
# Plotly dark-theme helper
# --------------------------------------------------------------------------
def _style(fig):
    fig.update_layout(
        paper_bgcolor=BG, plot_bgcolor=PANEL, font_color=TEXT,
        title_font_color=TEXT, title_font_size=15,
        margin=dict(l=10, r=10, t=46, b=10), height=360,
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(gridcolor="#23232b", zeroline=False)
    fig.update_yaxes(gridcolor="#23232b", zeroline=False)
    return fig


# --------------------------------------------------------------------------
# Data + recommender
# --------------------------------------------------------------------------
@st.cache_data
def load_data():
    df = pd.read_csv(CSV_PATH)
    df = df.sort_values("rating", ascending=False).drop_duplicates("title").reset_index(drop=True)
    df["profit_musd"] = (df["revenue_musd"] - df["budget_musd"]).round(2)
    df["roi"] = (df["revenue_musd"] / df["budget_musd"]).round(2)
    df["is_hit"] = df["rating"] >= 8.5
    return df


@st.cache_data
def build_similarity(df):
    """Content-based feature matrix: genre + platform one-hot, scaled rating,
    plus shared lead actors. Returns L2-normalized matrix for cosine similarity."""
    genre = pd.get_dummies(df["genre"])
    plat = pd.get_dummies(df["platform"]) * 0.5
    actor = pd.get_dummies(df["main_actor"]) * 0.7
    actress = pd.get_dummies(df["main_actress"]) * 0.7
    rating = (df[["rating"]] - df["rating"].mean()) / df["rating"].std()
    feats = pd.concat([genre, plat, actor, actress, rating * 0.6], axis=1).fillna(0).values.astype(float)
    norms = np.linalg.norm(feats, axis=1, keepdims=True)
    norms[norms == 0] = 1
    return feats / norms


def recommend(df, sim, title, k=6):
    idx = df.index[df["title"] == title]
    if len(idx) == 0:
        return pd.DataFrame()
    i = idx[0]
    scores = sim @ sim[i]
    order = np.argsort(-scores)
    order = [j for j in order if j != i][:k]
    out = df.iloc[order].copy()
    out["match"] = (scores[order] * 100).round(0).astype(int)
    return out


def poster(genre):
    grad = POSTER_GRAD.get(genre, "#2a2a33,#0b0b0f")
    emoji = GENRE_EMOJI.get(genre, "🎬")
    return grad, emoji


def drama_card(row, show_match=False):
    grad, emoji = poster(row["genre"])
    match = f'<span class="badge gold">{int(row["match"])}% match</span>' if show_match and "match" in row else ""
    hit = '<span class="badge">HIT</span>' if row.get("is_hit") else ""
    st.markdown(f"""
    <div class="card">
      <div class="poster" style="background:linear-gradient(160deg,{grad});">{emoji}</div>
      <div class="title">{row['title']}</div>
      <div class="meta">{row['genre']} • {int(row['release_year'])} • {row['platform']}</div>
      <div class="meta" style="margin-top:6px;">⭐ <b style="color:{GOLD}">{row['rating']}</b>
          &nbsp; 👁️ {row['viewers_millions']}M &nbsp; {hit} {match}</div>
    </div>
    """, unsafe_allow_html=True)


# --------------------------------------------------------------------------
# Load
# --------------------------------------------------------------------------
if not os.path.exists(CSV_PATH):
    # Self-healing: if the dataset isn't present (e.g. fresh cloud deploy),
    # generate it on the fly. The generator uses only the standard library.
    import importlib.util
    _gen = os.path.join(ROOT, "scripts", "generate_dataset.py")
    _spec = importlib.util.spec_from_file_location("generate_dataset", _gen)
    _mod = importlib.util.module_from_spec(_spec)
    with st.spinner("Preparing the K-Drama dataset for the first time…"):
        _spec.loader.exec_module(_mod)
        _mod.main()

df = load_data()
sim = build_similarity(df)

# --------------------------------------------------------------------------
# Sidebar filters
# --------------------------------------------------------------------------
st.sidebar.markdown("## 🎬 Filters")
genres = sorted(df["genre"].unique())
platforms = sorted(df["platform"].unique())
yr_min, yr_max = int(df["release_year"].min()), int(df["release_year"].max())

sel_genres = st.sidebar.multiselect("Genre", genres, default=[])
sel_plats = st.sidebar.multiselect("Platform", platforms, default=[])
yr_range = st.sidebar.slider("Release year", yr_min, yr_max, (yr_min, yr_max))
min_rating = st.sidebar.slider("Minimum rating", 4.0, 10.0, 4.0, 0.1)
search = st.sidebar.text_input("🔎 Search drama title")

f = df.copy()
if sel_genres: f = f[f["genre"].isin(sel_genres)]
if sel_plats: f = f[f["platform"].isin(sel_plats)]
f = f[(f["release_year"].between(*yr_range)) & (f["rating"] >= min_rating)]
if search: f = f[f["title"].str.contains(search, case=False, na=False)]

st.sidebar.markdown(f"---\n**{len(f):,}** dramas match your filters")
st.sidebar.caption("Built by a Senior Data Analyst • dataset is synthetic & for demo")

# --------------------------------------------------------------------------
# Hero + KPIs
# --------------------------------------------------------------------------
st.markdown(f"""
<div class="hero">
  <h1>K-DRAMA <span class="accent">ANALYTICS</span> 🍿</h1>
  <p>What makes a drama a hit? — an executive dashboard over {len(df):,} K-Dramas.</p>
</div>
""", unsafe_allow_html=True)


def kpi(col, label, value):
    col.markdown(f'<div class="kpi"><div class="label">{label}</div>'
                 f'<div class="value">{value}</div></div>', unsafe_allow_html=True)


c1, c2, c3, c4, c5 = st.columns(5)
kpi(c1, "Dramas", f"{len(f):,}")
kpi(c2, "Avg Rating", f"{f['rating'].mean():.2f}" if len(f) else "—")
kpi(c3, "Hit Rate", f"{100*f['is_hit'].mean():.1f}%" if len(f) else "—")
kpi(c4, "Total Viewers", f"{f['viewers_millions'].sum()/1000:.1f}B")
kpi(c5, "Total Revenue", f"${f['revenue_musd'].sum()/1000:.1f}B")
st.write("")

# --------------------------------------------------------------------------
# Tabs
# --------------------------------------------------------------------------
tab_overview, tab_explore, tab_rec, tab_fun, tab_concl = st.tabs(
    ["📊 Overview", "🔍 Explore & Top-Rated", "🤖 Recommendations", "🎉 Fun Stats", "🧠 Analyst Conclusion"]
)

# ---- OVERVIEW ----
with tab_overview:
    if len(f) == 0:
        st.warning("No dramas match the current filters.")
    else:
        a, b = st.columns(2)
        with a:
            top = f.nlargest(10, "rating").sort_values("rating")
            fig = px.bar(top, x="rating", y="title", orientation="h", color="rating",
                         color_continuous_scale=["#7f1d1d", RED, GOLD], title="Top 10 Highest-Rated")
            fig.update_layout(coloraxis_showscale=False)
            st.plotly_chart(_style(fig), width="stretch")

            gv = f.groupby("genre")["viewers_millions"].sum().sort_values().tail(12).reset_index()
            fig = px.bar(gv, x="viewers_millions", y="genre", orientation="h",
                         title="Most Popular Genres (total viewers, M)")
            fig.update_traces(marker_color=GOLD)
            st.plotly_chart(_style(fig), width="stretch")
        with b:
            fig = px.histogram(f, x="rating", nbins=30, title="Ratings Distribution")
            fig.update_traces(marker_color="#22d3ee")
            fig.add_vline(x=8.5, line_dash="dash", line_color=RED, annotation_text="Hit ≥ 8.5")
            st.plotly_chart(_style(fig), width="stretch")

            yr = f.groupby("release_year").agg(titles=("title", "size"),
                                               avg_rating=("rating", "mean")).reset_index()
            fig = go.Figure()
            fig.add_bar(x=yr["release_year"], y=yr["titles"], name="Titles", marker_color="#2a2a33")
            fig.add_scatter(x=yr["release_year"], y=yr["avg_rating"], name="Avg rating",
                            yaxis="y2", line=dict(color=GOLD, width=3))
            fig.update_layout(title="Output & Quality Over Time",
                              yaxis2=dict(overlaying="y", side="right", showgrid=False))
            st.plotly_chart(_style(fig), width="stretch")

        # Platform comparison + revenue
        a, b = st.columns(2)
        with a:
            pl = (f.groupby("platform").filter(lambda g: len(g) >= 10)
                    .groupby("platform")["rating"].mean().sort_values().reset_index())
            fig = px.bar(pl, x="rating", y="platform", orientation="h",
                         title="Best Platform (avg rating, ≥10 titles)", color="rating",
                         color_continuous_scale=["#7f1d1d", RED, GOLD])
            fig.update_layout(coloraxis_showscale=False)
            st.plotly_chart(_style(fig), width="stretch")
        with b:
            rev = f.nlargest(10, "revenue_musd").sort_values("revenue_musd")
            fig = go.Figure()
            fig.add_bar(y=rev["title"], x=rev["revenue_musd"], name="Revenue",
                        orientation="h", marker_color="#34d399")
            fig.add_bar(y=rev["title"], x=rev["budget_musd"], name="Budget",
                        orientation="h", marker_color=RED)
            fig.update_layout(title="Highest-Revenue Dramas vs Budget ($M)", barmode="overlay")
            st.plotly_chart(_style(fig), width="stretch")

# ---- EXPLORE ----
with tab_explore:
    st.subheader("Top-rated dramas matching your filters")
    top = f.nlargest(12, "rating")
    for chunk_start in range(0, len(top), 4):
        cols = st.columns(4)
        for col, (_, row) in zip(cols, top.iloc[chunk_start:chunk_start+4].iterrows()):
            with col:
                drama_card(row)
    st.write("")
    st.subheader("Full table")
    st.dataframe(
        f[["title", "release_year", "genre", "platform", "rating",
           "viewers_millions", "revenue_musd", "awards_won"]]
        .sort_values("rating", ascending=False).reset_index(drop=True),
        width="stretch", height=380,
    )

# ---- RECOMMENDATIONS ----
with tab_rec:
    st.subheader("🤖 If you liked this drama, watch these…")
    default = "Crash Landing on You" if "Crash Landing on You" in df["title"].values else df.iloc[0]["title"]
    pick = st.selectbox("Pick a drama you loved",
                        sorted(df["title"].unique()),
                        index=sorted(df["title"].unique()).index(default))
    base = df[df["title"] == pick].iloc[0]
    st.markdown(f"Because you liked **{pick}** "
                f"({base['genre']} • ⭐{base['rating']} • {base['platform']}), our engine suggests:")
    recs = recommend(df, sim, pick, k=8)
    for chunk_start in range(0, len(recs), 4):
        cols = st.columns(4)
        for col, (_, row) in zip(cols, recs.iloc[chunk_start:chunk_start+4].iterrows()):
            with col:
                drama_card(row, show_match=True)
    st.caption("Content-based engine: cosine similarity over genre, platform, lead cast & rating profile.")

# ---- FUN STATS ----
with tab_fun:
    st.subheader("🎉 Fun statistics")
    longest = df.loc[df["episodes"].idxmax()]
    best_roi = df[df["budget_musd"] > 5].nlargest(1, "roi").iloc[0]
    most_awards = df.loc[df["awards_won"].idxmax()]
    c1, c2, c3 = st.columns(3)
    kpi(c1, "📺 Longest Drama", f"{longest['title']} ({int(longest['episodes'])} eps)")
    kpi(c2, "💰 Best ROI", f"{best_roi['title']} ({best_roi['roi']}x)")
    kpi(c3, "🏆 Most Awarded", f"{most_awards['title']} ({int(most_awards['awards_won'])})")
    st.write("")
    c1, c2 = st.columns(2)
    with c1:
        actor_counts = pd.concat([df["main_actor"], df["main_actress"]])
        actor_counts = actor_counts[~actor_counts.str.startswith(("Actor ", "Actress "))]
        lb = actor_counts.value_counts().head(12).sort_values().reset_index()
        lb.columns = ["star", "appearances"]
        fig = px.bar(lb, x="appearances", y="star", orientation="h",
                     title="Most Prolific Leads (appearances)")
        fig.update_traces(marker_color="#a78bfa")
        st.plotly_chart(_style(fig), width="stretch")
    with c2:
        sc = df.sample(min(1500, len(df)), random_state=1)
        fig = px.scatter(sc, x="budget_musd", y="rating", color="genre",
                         size="viewers_millions", title="Does a bigger budget buy a better rating?",
                         color_discrete_sequence=SEQ, opacity=0.7)
        st.plotly_chart(_style(fig), width="stretch")

# ---- CONCLUSION ----
with tab_concl:
    hit = df[df["is_hit"]]
    rest = df[~df["is_hit"]]
    budget_lift = (hit["budget_musd"].mean() / rest["budget_musd"].mean() - 1) * 100
    corr_b = df["budget_musd"].corr(df["rating"])
    corr_v = df["viewers_millions"].corr(df["rating"])
    top_genre_rating = df.groupby("genre")["rating"].mean().idxmax()
    top_plat = (df.groupby("platform").filter(lambda g: len(g) >= 20)
                  .groupby("platform")["rating"].mean().idxmax())

    st.subheader("🧠 Data Analyst Conclusion — What Makes a K-Drama a Hit?")
    st.markdown(f"""
After analysing **{len(df):,} dramas**, four levers separate hits (rating ≥ 8.5) from the rest:

1. **Budget buys quality — to a point.** Hits are funded **{budget_lift:.0f}% higher** on average
   (${hit['budget_musd'].mean():.0f}M vs ${rest['budget_musd'].mean():.0f}M). Budget correlates with
   rating at **r = {corr_b:.2f}** — money matters, but it is not the whole story.

2. **Word-of-mouth is the real engine.** Rating correlates with viewership at **r = {corr_v:.2f}** —
   the single strongest relationship in the data. Great dramas pull audiences; audiences create hits.

3. **Platform & genre tilt the odds.** **{top_plat}** posts the highest average rating among major
   platforms, and **{top_genre_rating}** is the strongest-rating genre. Distribution reach plus the
   right genre fit meaningfully raise the ceiling.

4. **Star power compounds it.** The actor leaderboard shows a small group of bankable leads recurring
   across hit after hit — casting a proven lead is a measurable success factor.

> **The hit formula:** *a well-funded production, in a favourable genre, on a high-reach platform,
> led by a bankable star — which then earns its rating through strong word-of-mouth.*

Hits return an average ROI of **{hit['roi'].mean():.1f}x** vs **{rest['roi'].mean():.1f}x** for the
rest, so the quality investment pays back commercially. *(Dataset is synthetic, for demonstration.)*
    """)


def _placeholder():
    pass
