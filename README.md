# 🎬 K-Drama Analytics Dashboard — *What Makes a Drama a Hit?*

A complete, end-to-end **data-analyst portfolio project** that generates a realistic
K-Drama dataset, models it in **SQL**, analyses it in **Python**, and presents the
findings in a premium, **Netflix-style Streamlit dashboard** — the kind of thing you
could put in front of streaming executives.

> **Goal:** discover the patterns behind successful K-Dramas using SQL + Python.
> **Dataset:** 5,200 synthetic-but-believable dramas (real hit titles seeded in for flavour).
> *All figures are synthetic and for demonstration only.*

---

## ✨ Highlights

- **5,200+ records** with budget, revenue, ratings, viewers, cast, awards & reviews.
- **Realistic correlations baked in** — ratings driven by budget + star power + platform
  prestige, so the analysis surfaces *genuine* patterns (rating ↔ viewers r ≈ 0.84).
- **SQL layer**: schema, indexes, a `hit_dramas` view, and 8 business-question queries.
- **Python layer**: cleaning, KPIs, the 8 analyses in pandas, 6 saved charts, auto-insights.
- **Streamlit dashboard**: search, multi-filter, top-rated cards, an **AI-style
  recommender** ("If you liked *Crash Landing on You*, watch these…"), fun stats, and a
  written **Data Analyst Conclusion**.

---

## 📁 Folder structure

```
kdrama-analytics-dashboard/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── kdramas.csv          # generated dataset (5,200 rows)
│   └── kdrama.db            # SQLite database (built from the CSV)
├── sql/
│   ├── schema.sql           # CREATE TABLE + indexes + hit_dramas view
│   └── queries.sql          # the 8 analysis queries (+ bonus)
├── scripts/
│   ├── generate_dataset.py  # stdlib only -> data/kdramas.csv
│   ├── build_database.py    # stdlib sqlite3 -> data/kdrama.db
│   └── analysis.py          # pandas/matplotlib -> KPIs, insights, charts
├── charts/                  # 6 PNG charts (Netflix dark theme)
└── app/
    └── streamlit_app.py     # the interactive dashboard
```

---

## 🚀 Quick start

> On Windows, use `py` instead of `python` if that's how Python is installed.

**1. (Optional) create a virtual environment**
```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Generate the data & database** *(no dependencies needed for these two)*
```bash
python scripts/generate_dataset.py     # -> data/kdramas.csv  (5,200 rows)
python scripts/build_database.py        # -> data/kdrama.db
```

**4. Run the Python analysis** *(prints KPIs + insights, writes charts/)*
```bash
python scripts/analysis.py
```

**5. Launch the dashboard** 🎉
```bash
streamlit run app/streamlit_app.py
```
Then open the local URL Streamlit prints (usually `http://localhost:8501`).

---

## 🗄️ The dataset

| Column | Description |
|---|---|
| `drama_id` | Unique id |
| `title` | Drama title |
| `release_year` | 2003–2025 |
| `genre` | One of 20 genres |
| `episodes` | Episode count |
| `rating` | MyDramaList/IMDb-style score (0–10) |
| `viewers_millions` | Estimated total viewers (M) |
| `platform` | Netflix, Disney+, tvN, JTBC, SBS, … |
| `main_actor` / `main_actress` | Lead cast |
| `country` | Mostly South Korea |
| `budget_musd` / `revenue_musd` | Production budget / revenue ($M) |
| `awards_won` | Awards count |
| `user_reviews` | Number of user reviews |

---

## ❓ Business questions answered (`sql/queries.sql`)

1. Top 10 highest-rated dramas
2. Most popular genres
3. Which actors appear in the most **hit** dramas
4. Highest-revenue dramas (with profit & ROI)
5. Best platform for K-Dramas
6. Average ratings by genre
7. Most successful release year
8. Award-winning trends (by genre & over time)
   - **Bonus:** what correlates with a high rating (hit vs non-hit comparison)

Run them against the SQLite DB, e.g.:
```bash
sqlite3 data/kdrama.db ".read sql/queries.sql"
```

---

## 📊 Visualizations (`charts/`)

`analysis.py` writes six publication-quality charts in a Netflix dark palette:
top dramas, genre popularity, ratings distribution, actor leaderboard,
revenue-vs-budget comparison, and the yearly output/quality trend.

---

## 🤖 Recommendation engine

A lightweight **content-based** recommender (cosine similarity over genre, platform,
lead cast and rating profile) powers the *"If you liked X, watch these…"* feature in the
dashboard. No heavy ML dependency — just NumPy.

---

## 🧠 Data Analyst Conclusion (preview)

Hits (rating ≥ 8.5) are funded markedly higher than the rest and earn it back, but the
strongest signal is **word-of-mouth**: rating correlates with viewership at ~**0.84**.
The practical hit formula that emerges:

> *A well-funded production, in a favourable genre, on a high-reach platform, led by a
> bankable star — which then earns its rating through strong word-of-mouth.*

The full, data-driven write-up lives in the dashboard's **Analyst Conclusion** tab.

---

## 🛠️ Tech stack

Python · pandas · NumPy · matplotlib · SQLite · Plotly · Streamlit

*Dataset is procedurally generated and fictional; real drama titles are included only to
make the recommender and examples feel authentic.*
