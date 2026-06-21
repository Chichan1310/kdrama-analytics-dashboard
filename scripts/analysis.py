"""
analysis.py
-----------
The "Data Analyst" workhorse:
  1. Loads + cleans the data
  2. Computes headline KPIs
  3. Runs the 8 business questions (same logic as sql/queries.sql, in pandas)
  4. Saves 6 publication-quality charts to /charts (Netflix dark aesthetic)
  5. Prints an auto-generated insight summary

Requires: pandas, numpy, matplotlib   (all in requirements.txt)
Run AFTER generate_dataset.py.
"""

import os
import textwrap

import matplotlib
matplotlib.use("Agg")  # headless, no display needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
CSV_PATH = os.path.join(ROOT, "data", "kdramas.csv")
CHARTS = os.path.join(ROOT, "charts")
os.makedirs(CHARTS, exist_ok=True)

# ---- Netflix / K-Drama dark palette -------------------------------------
BG = "#0b0b0f"
PANEL = "#16161d"
RED = "#E50914"
GOLD = "#F5C518"
TEXT = "#f5f5f5"
MUTED = "#9aa0a6"
ACCENTS = ["#E50914", "#F5C518", "#22d3ee", "#a78bfa", "#34d399", "#fb7185", "#f59e0b"]

plt.rcParams.update({
    "figure.facecolor": BG, "axes.facecolor": PANEL, "savefig.facecolor": BG,
    "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.edgecolor": "#2a2a33", "axes.grid": True,
    "grid.color": "#23232b", "font.size": 11, "axes.titlesize": 14,
    "axes.titleweight": "bold", "figure.autolayout": True,
})


# =========================================================================
# 1. LOAD + CLEAN
# =========================================================================
def load_clean():
    df = pd.read_csv(CSV_PATH)

    # de-duplicate on title (keep highest rated), drop impossible values
    df = df.sort_values("rating", ascending=False).drop_duplicates("title")
    df = df[(df["rating"].between(0, 10)) & (df["episodes"] > 0)]
    df = df[df["budget_musd"] > 0]

    # engineered analyst columns
    df["profit_musd"] = (df["revenue_musd"] - df["budget_musd"]).round(2)
    df["roi"] = (df["revenue_musd"] / df["budget_musd"]).round(2)
    df["is_hit"] = df["rating"] >= 8.5
    df["decade"] = (df["release_year"] // 10 * 10).astype(int)

    df = df.reset_index(drop=True)
    return df


# =========================================================================
# 2. KPIs
# =========================================================================
def kpis(df):
    return {
        "total_dramas": len(df),
        "avg_rating": round(df["rating"].mean(), 2),
        "hit_rate_pct": round(100 * df["is_hit"].mean(), 1),
        "total_viewers_b": round(df["viewers_millions"].sum() / 1000, 2),
        "total_revenue_b": round(df["revenue_musd"].sum() / 1000, 2),
        "avg_roi": round(df["roi"].mean(), 2),
        "total_awards": int(df["awards_won"].sum()),
        "top_genre": df.groupby("genre")["viewers_millions"].sum().idxmax(),
        "top_platform": (
            df.groupby("platform").filter(lambda g: len(g) >= 20)
              .groupby("platform")["rating"].mean().idxmax()
        ),
    }


# =========================================================================
# 3. BUSINESS QUESTIONS
# =========================================================================
def analyses(df):
    out = {}
    out["top10"] = df.nlargest(10, "rating")[
        ["title", "release_year", "genre", "platform", "rating", "viewers_millions"]
    ]

    out["genres"] = (
        df.groupby("genre")
          .agg(drama_count=("title", "size"),
               avg_rating=("rating", "mean"),
               total_viewers_m=("viewers_millions", "sum"))
          .round(2).sort_values("total_viewers_m", ascending=False)
    )

    talent = pd.concat([
        df[["main_actor", "rating", "revenue_musd"]].rename(columns={"main_actor": "star"}),
        df[["main_actress", "rating", "revenue_musd"]].rename(columns={"main_actress": "star"}),
    ])
    talent = talent[~talent["star"].str.startswith(("Actor ", "Actress "))]
    leaderboard = (
        talent.assign(is_hit=talent["rating"] >= 8.5)
              .groupby("star")
              .agg(total_dramas=("star", "size"),
                   hit_dramas=("is_hit", "sum"),
                   avg_rating=("rating", "mean"),
                   total_revenue_m=("revenue_musd", "sum"))
              .round(2)
    )
    out["actors"] = (leaderboard[leaderboard["hit_dramas"] > 0]
                     .sort_values(["hit_dramas", "avg_rating"], ascending=False).head(15))

    out["revenue"] = df.nlargest(10, "revenue_musd")[
        ["title", "release_year", "platform", "budget_musd", "revenue_musd", "profit_musd", "roi"]
    ]

    out["platforms"] = (
        df.groupby("platform")
          .agg(titles=("title", "size"), avg_rating=("rating", "mean"),
               avg_viewers_m=("viewers_millions", "mean"),
               total_revenue_m=("revenue_musd", "sum"),
               total_awards=("awards_won", "sum"))
          .round(2)
    )
    out["platforms"] = out["platforms"][out["platforms"]["titles"] >= 20] \
        .sort_values("avg_rating", ascending=False)

    out["years"] = (
        df.groupby("release_year")
          .agg(titles=("title", "size"), avg_rating=("rating", "mean"),
               hits=("is_hit", "sum"), total_revenue_m=("revenue_musd", "sum"))
          .round(2)
    )

    out["hit_vs_rest"] = (
        df.assign(bucket=np.where(df["is_hit"], "Hit (>=8.5)", "Non-hit"))
          .groupby("bucket")
          .agg(titles=("title", "size"), avg_budget_m=("budget_musd", "mean"),
               avg_episodes=("episodes", "mean"),
               avg_viewers_m=("viewers_millions", "mean"),
               avg_revenue_m=("revenue_musd", "mean"))
          .round(2)
    )
    return out


# =========================================================================
# 4. VISUALIZATIONS  -> /charts
# =========================================================================
def _save(fig, name):
    path = os.path.join(CHARTS, name)
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    print(f"   -> {os.path.relpath(path, ROOT)}")


def charts(df, a):
    # (1) Top dramas
    fig, ax = plt.subplots(figsize=(9, 5))
    d = a["top10"].iloc[::-1]
    ax.barh(d["title"], d["rating"], color=RED)
    ax.set_title("Top 10 Highest-Rated K-Dramas")
    ax.set_xlabel("Rating"); ax.set_xlim(8, 10)
    for y, (r, t) in enumerate(zip(d["rating"], d["title"])):
        ax.text(r + 0.02, y, f"{r}", va="center", color=GOLD, fontweight="bold")
    _save(fig, "01_top_dramas.png")

    # (2) Genre popularity
    fig, ax = plt.subplots(figsize=(9, 5))
    g = a["genres"].head(12).iloc[::-1]
    ax.barh(g.index, g["total_viewers_m"], color=GOLD)
    ax.set_title("Most Popular Genres (by total viewers)")
    ax.set_xlabel("Total viewers (millions)")
    _save(fig, "02_genre_popularity.png")

    # (3) Ratings distribution
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(df["rating"], bins=30, color="#22d3ee", edgecolor=BG)
    ax.axvline(8.5, color=RED, ls="--", lw=2, label="Hit threshold (8.5)")
    ax.axvline(df["rating"].mean(), color=GOLD, ls="--", lw=2,
               label=f"Mean ({df['rating'].mean():.2f})")
    ax.set_title("Ratings Distribution"); ax.set_xlabel("Rating"); ax.set_ylabel("Count")
    ax.legend(facecolor=PANEL, edgecolor="#2a2a33", labelcolor=TEXT)
    _save(fig, "03_ratings_distribution.png")

    # (4) Actor leaderboard
    fig, ax = plt.subplots(figsize=(9, 6))
    lb = a["actors"].head(12).iloc[::-1]
    ax.barh(lb.index, lb["hit_dramas"], color="#a78bfa")
    ax.set_title("Actor / Actress Leaderboard (hit dramas, rating >= 8.5)")
    ax.set_xlabel("Number of hit dramas")
    _save(fig, "04_actor_leaderboard.png")

    # (5) Revenue comparison
    fig, ax = plt.subplots(figsize=(9, 5))
    rev = a["revenue"].iloc[::-1]
    ax.barh(rev["title"], rev["revenue_musd"], color="#34d399", label="Revenue")
    ax.barh(rev["title"], rev["budget_musd"], color=RED, alpha=0.8, label="Budget")
    ax.set_title("Highest-Revenue Dramas: Revenue vs Budget")
    ax.set_xlabel("Million USD")
    ax.legend(facecolor=PANEL, edgecolor="#2a2a33", labelcolor=TEXT)
    _save(fig, "05_revenue_comparison.png")

    # (6) Yearly trend
    fig, ax = plt.subplots(figsize=(9, 5))
    y = a["years"]
    ax.bar(y.index, y["titles"], color="#2a2a33", label="Titles released")
    ax2 = ax.twinx()
    ax2.plot(y.index, y["avg_rating"], color=GOLD, marker="o", lw=2, label="Avg rating")
    ax.set_title("K-Drama Output & Quality Over Time")
    ax.set_xlabel("Release year"); ax.set_ylabel("Titles", color=MUTED)
    ax2.set_ylabel("Avg rating", color=GOLD); ax2.grid(False)
    ax.legend(loc="upper left", facecolor=PANEL, edgecolor="#2a2a33", labelcolor=TEXT)
    ax2.legend(loc="lower right", facecolor=PANEL, edgecolor="#2a2a33", labelcolor=TEXT)
    _save(fig, "06_yearly_trend.png")


# =========================================================================
# 5. AUTO INSIGHTS
# =========================================================================
def insights(df, k, a):
    hit, rest = a["hit_vs_rest"].loc["Hit (>=8.5)"], a["hit_vs_rest"].loc["Non-hit"]
    budget_lift = (hit["avg_budget_m"] / rest["avg_budget_m"] - 1) * 100
    corr_budget = df["budget_musd"].corr(df["rating"])
    corr_views = df["viewers_millions"].corr(df["rating"])
    best_year = a["years"]["avg_rating"].idxmax()

    lines = [
        f"Catalog of {k['total_dramas']:,} dramas, avg rating {k['avg_rating']}, "
        f"hit rate {k['hit_rate_pct']}%.",
        f"Most-watched genre: {k['top_genre']}. Highest-rated platform: {k['top_platform']}.",
        f"Hits cost {budget_lift:+.0f}% more to make than non-hits "
        f"(${hit['avg_budget_m']}M vs ${rest['avg_budget_m']}M) and earn "
        f"${hit['avg_revenue_m']}M vs ${rest['avg_revenue_m']}M on average.",
        f"Rating correlates with budget (r={corr_budget:.2f}) and viewership (r={corr_views:.2f}).",
        f"Best year for quality: {best_year} (avg rating {a['years'].loc[best_year, 'avg_rating']}).",
    ]
    return lines


def main():
    df = load_clean()
    k = kpis(df)
    a = analyses(df)

    print("=" * 64)
    print(" K-DRAMA ANALYTICS  |  What Makes a Drama a Hit?")
    print("=" * 64)
    print("\n[KPIs]")
    for key, val in k.items():
        print(f"   {key:<18}: {val}")

    print("\n[Top 10 Highest-Rated]")
    print(a["top10"].to_string(index=False))

    print("\n[Hit vs Non-hit]")
    print(a["hit_vs_rest"].to_string())

    print("\n[Charts]")
    charts(df, a)

    print("\n[Data Analyst Insights]")
    for line in insights(df, k, a):
        print(textwrap.fill("- " + line, width=80, subsequent_indent="  "))
    print()


if __name__ == "__main__":
    main()
