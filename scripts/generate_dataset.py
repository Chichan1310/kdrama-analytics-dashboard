"""
generate_dataset.py
--------------------
Generates a realistic, fun K-Drama dataset with 5,000+ records.

Design notes (why the data is *believable*, not just random):
  * Ratings are driven by a hidden "quality" score that blends budget,
    platform prestige and star power -> so analysis reveals real patterns.
  * Viewers scale with rating AND platform reach (Netflix reaches more
    eyeballs than a niche cable channel).
  * Revenue = budget * a hype multiplier that grows with rating/viewers.
  * Awards and user reviews both grow with rating + popularity.

Uses ONLY the Python standard library, so it runs anywhere with no pip install.

Output: data/kdramas.csv
"""

import csv
import os
import random
from datetime import date

random.seed(42)  # reproducible dataset

# --------------------------------------------------------------------------
# Reference pools
# --------------------------------------------------------------------------

GENRES = [
    "Romance", "Romantic Comedy", "Melodrama", "Thriller", "Crime",
    "Fantasy", "Historical", "Medical", "Legal", "Action",
    "Mystery", "Slice of Life", "Comedy", "Horror", "Sci-Fi",
    "Family", "Coming-of-Age", "Revenge", "Workplace", "Zombie",
]

# Platform -> (reach_factor, prestige). Reach drives viewers, prestige nudges rating.
PLATFORMS = {
    "Netflix":      (1.00, 0.40),
    "Disney+":      (0.78, 0.30),
    "Apple TV+":    (0.55, 0.45),
    "Viki":         (0.62, 0.10),
    "Coupang Play": (0.50, 0.15),
    "Wavve":        (0.58, 0.10),
    "tvN":          (0.82, 0.25),
    "JTBC":         (0.74, 0.20),
    "SBS":          (0.80, 0.10),
    "KBS":          (0.76, 0.05),
    "MBC":          (0.72, 0.05),
}

# Star power 0-1: a bankable lead nudges rating + viewers up.
ACTORS = {
    "Hyun Bin": 0.95, "Lee Min-ho": 0.93, "Gong Yoo": 0.94, "Song Joong-ki": 0.92,
    "Park Seo-joon": 0.90, "Kim Soo-hyun": 0.93, "Lee Jong-suk": 0.88,
    "Ji Chang-wook": 0.87, "Lee Jun-ho": 0.85, "Cha Eun-woo": 0.84,
    "Nam Joo-hyuk": 0.83, "Park Bo-gum": 0.89, "Jung Hae-in": 0.84,
    "Song Kang": 0.82, "Kim Seon-ho": 0.83, "Lee Do-hyun": 0.80,
    "Ahn Hyo-seop": 0.79, "Rowoon": 0.76, "Wi Ha-joon": 0.78,
    "Yoo Ah-in": 0.81, "Lee Jung-jae": 0.90, "Park Hyung-sik": 0.82,
    "Joo Ji-hoon": 0.80, "Kim Woo-bin": 0.85, "Lee Seung-gi": 0.79,
    "Yeo Jin-goo": 0.77, "Ok Taec-yeon": 0.74, "Kang Ha-neul": 0.81,
    "Jang Ki-yong": 0.78, "Byeon Woo-seok": 0.76,
}

ACTRESSES = {
    "Son Ye-jin": 0.94, "Song Hye-kyo": 0.93, "IU (Lee Ji-eun)": 0.95,
    "Park Shin-hye": 0.90, "Bae Suzy": 0.89, "Kim Tae-ri": 0.88,
    "Jun Ji-hyun": 0.93, "Kim Go-eun": 0.89, "Han So-hee": 0.86,
    "Seo Ye-ji": 0.84, "Nam Ji-hyun": 0.79, "Shin Min-a": 0.87,
    "Park Min-young": 0.86, "Kim Ji-won": 0.87, "Jung Ho-yeon": 0.83,
    "Lee Sung-kyung": 0.81, "Han Hyo-joo": 0.84, "Kim Yoo-jung": 0.83,
    "Kim So-hyun": 0.82, "Go Youn-jung": 0.80, "Kim Da-mi": 0.83,
    "Jisoo": 0.82, "Karina": 0.75, "Lee Bo-young": 0.83,
    "Jeon Yeo-been": 0.79, "Chae Soo-bin": 0.78, "Kim Hye-yoon": 0.77,
    "Go Min-si": 0.76, "Roh Jeong-eui": 0.74, "Jung Da-bin": 0.72,
}

COUNTRIES = ["South Korea"] * 24 + ["Japan", "China", "Thailand", "USA (remake)"]

# Word banks for procedurally generated titles.
TITLE_ADJ = [
    "Crash", "Secret", "Hidden", "Eternal", "Midnight", "Crimson", "Silent",
    "Golden", "Lonely", "Sweet", "Dangerous", "Forbidden", "Shining", "Frozen",
    "Burning", "Whispering", "Endless", "Velvet", "Twilight", "Stormy",
]
TITLE_NOUN = [
    "Love", "Heart", "Garden", "Memory", "Promise", "Kingdom", "Romance",
    "Affair", "Confession", "Letter", "Dream", "Destiny", "Mansion", "City",
    "Hospital", "Office", "Academy", "Inheritance", "Detective", "Empress",
]
TITLE_TEMPLATES = [
    "{adj} {noun}", "The {noun} of {adj} Days", "{noun} in Seoul",
    "{adj} {noun}: Season 2", "My {adj} {noun}", "{noun}, Again",
    "When the {noun} Blooms", "Goodbye, {noun}", "{adj} {noun} Diaries",
    "Reborn as a {noun}",
]

# --------------------------------------------------------------------------
# Curated REAL hit dramas (so the recommender + examples feel authentic).
# Fields: title, year, genre, episodes, platform, actor, actress
# --------------------------------------------------------------------------
CURATED = [
    ("Crash Landing on You", 2019, "Romance", 16, "Netflix", "Hyun Bin", "Son Ye-jin"),
    ("Goblin", 2016, "Fantasy", 16, "tvN", "Gong Yoo", "Kim Go-eun"),
    ("Descendants of the Sun", 2016, "Romance", 16, "KBS", "Song Joong-ki", "Song Hye-kyo"),
    ("Squid Game", 2021, "Thriller", 9, "Netflix", "Lee Jung-jae", "Jung Ho-yeon"),
    ("Itaewon Class", 2020, "Workplace", 16, "JTBC", "Park Seo-joon", "Kim Da-mi"),
    ("Vincenzo", 2021, "Crime", 20, "tvN", "Song Joong-ki", "Jeon Yeo-been"),
    ("Hometown Cha-Cha-Cha", 2021, "Romantic Comedy", 16, "Netflix", "Kim Seon-ho", "Shin Min-a"),
    ("It's Okay to Not Be Okay", 2020, "Melodrama", 16, "Netflix", "Kim Soo-hyun", "Seo Ye-ji"),
    ("Reply 1988", 2015, "Family", 20, "tvN", "Park Bo-gum", "Lee Hye-ri"),
    ("My Love from the Star", 2013, "Fantasy", 21, "SBS", "Kim Soo-hyun", "Jun Ji-hyun"),
    ("The Glory", 2022, "Revenge", 16, "Netflix", "Lee Do-hyun", "Song Hye-kyo"),
    ("Extraordinary Attorney Woo", 2022, "Legal", 16, "Netflix", "Kang Tae-oh", "Park Eun-bin"),
    ("Hospital Playlist", 2020, "Medical", 12, "tvN", "Jo Jung-suk", "Jeon Mi-do"),
    ("Sky Castle", 2018, "Melodrama", 20, "JTBC", "Yeom Jung-ah", "Lee Tae-ran"),
    ("Hotel del Luna", 2019, "Fantasy", 16, "tvN", "Yeo Jin-goo", "IU (Lee Ji-eun)"),
    ("Start-Up", 2020, "Romance", 16, "Netflix", "Nam Joo-hyuk", "Bae Suzy"),
    ("True Beauty", 2020, "Romantic Comedy", 16, "tvN", "Cha Eun-woo", "Moon Ga-young"),
    ("Business Proposal", 2022, "Romantic Comedy", 12, "Netflix", "Ahn Hyo-seop", "Kim Se-jeong"),
    ("Twenty-Five Twenty-One", 2022, "Coming-of-Age", 16, "tvN", "Nam Joo-hyuk", "Kim Tae-ri"),
    ("The King: Eternal Monarch", 2020, "Fantasy", 16, "SBS", "Lee Min-ho", "Kim Go-eun"),
    ("Kingdom", 2019, "Zombie", 6, "Netflix", "Joo Ji-hoon", "Bae Doona"),
    ("Sweet Home", 2020, "Horror", 10, "Netflix", "Song Kang", "Lee Si-young"),
    ("Strong Woman Do Bong-soon", 2017, "Romantic Comedy", 16, "JTBC", "Park Hyung-sik", "Park Bo-young"),
    ("While You Were Sleeping", 2017, "Fantasy", 32, "SBS", "Lee Jong-suk", "Bae Suzy"),
    ("Doctor Stranger", 2014, "Medical", 20, "SBS", "Lee Jong-suk", "Jin Se-yeon"),
    ("Signal", 2016, "Crime", 16, "tvN", "Lee Je-hoon", "Kim Hye-soo"),
    ("Stranger", 2017, "Mystery", 16, "tvN", "Cho Seung-woo", "Bae Doona"),
    ("My Mister", 2018, "Slice of Life", 16, "tvN", "Lee Sun-kyun", "IU (Lee Ji-eun)"),
    ("Crash Course in Romance", 2023, "Romantic Comedy", 16, "tvN", "Jung Kyung-ho", "Jeon Do-yeon"),
    ("Queen of Tears", 2024, "Melodrama", 16, "tvN", "Kim Soo-hyun", "Kim Ji-won"),
    ("Moving", 2023, "Action", 20, "Disney+", "Ryu Seung-ryong", "Han Hyo-joo"),
    ("Lovely Runner", 2024, "Fantasy", 16, "tvN", "Byeon Woo-seok", "Kim Hye-yoon"),
]


def quality_score(budget_musd, platform, actor_sp, actress_sp):
    """Hidden latent quality that ratings/awards are sampled around (0-1)."""
    reach, prestige = PLATFORMS[platform]
    budget_norm = min(budget_musd / 50.0, 1.0)          # caps influence
    star = (actor_sp + actress_sp) / 2.0
    base = (0.28 * budget_norm) + (0.30 * star) + (0.14 * prestige)
    return max(0.05, min(0.99, base + random.gauss(0, 0.085)))


def make_title(used):
    """Procedural unique title."""
    for _ in range(50):
        t = random.choice(TITLE_TEMPLATES).format(
            adj=random.choice(TITLE_ADJ), noun=random.choice(TITLE_NOUN)
        )
        if t not in used:
            used.add(t)
            return t
    # fallback guarantees uniqueness
    t = f"Untitled Drama {len(used)}"
    used.add(t)
    return t


def build_row(drama_id, title, year, genre, episodes, platform, actor, actress, curated=False):
    reach, _ = PLATFORMS[platform]
    actor_sp = ACTORS.get(actor, random.uniform(0.55, 0.75))
    actress_sp = ACTRESSES.get(actress, random.uniform(0.55, 0.75))

    # Budget per episode tends to be higher on streaming / recent years.
    base_per_ep = random.uniform(0.4, 2.2) * (1 + reach * 0.6) * (1 + max(0, year - 2012) * 0.03)
    budget = round(base_per_ep * episodes, 2)             # million USD

    q = quality_score(budget, platform, actor_sp, actress_sp)
    if curated:
        q = max(q, random.uniform(0.85, 0.98))            # real hits stay high

    rating = round(min(9.8, max(4.3, q * 7.2 + 3.85 + random.gauss(0, 0.28))), 1)

    # Viewers (millions) scale with rating^2 * reach, with noise.
    viewers = round(((rating - 4) ** 2) * reach * random.uniform(0.8, 1.6) + random.uniform(0.2, 3), 2)

    # Revenue = budget * hype multiplier (grows with rating + viewers).
    hype = 1.1 + (rating - 6) * 0.45 + viewers * 0.04
    revenue = round(max(budget * 0.6, budget * hype * random.uniform(0.8, 1.3)), 2)

    awards = max(0, int(round((rating - 7.0) * 3 * random.uniform(0.4, 1.3)))) if rating > 7 else 0
    reviews = int(max(150, (viewers * 1000 + (rating - 4) * 1500) * random.uniform(0.6, 1.4)))

    return {
        "drama_id": drama_id,
        "title": title,
        "release_year": year,
        "genre": genre,
        "episodes": episodes,
        "rating": rating,
        "viewers_millions": viewers,
        "platform": platform,
        "main_actor": actor,
        "main_actress": actress,
        "country": "South Korea" if curated else random.choice(COUNTRIES),
        "budget_musd": budget,
        "revenue_musd": revenue,
        "awards_won": awards,
        "user_reviews": reviews,
    }


def generate(n_total=5200):
    used_titles = set()
    rows = []
    did = 1

    # 1) curated real dramas
    for (title, year, genre, eps, plat, actor, actress) in CURATED:
        used_titles.add(title)
        rows.append(build_row(did, title, year, genre, eps, plat, actor, actress, curated=True))
        did += 1

    # 2) procedural dramas
    actor_names = list(ACTORS.keys())
    actress_names = list(ACTRESSES.keys())
    while did <= n_total:
        title = make_title(used_titles)
        year = random.choices(range(2003, 2026), weights=[1]*9 + [2,2,3,3,4,4,5,6,7,8,9,10,9,7])[0]
        genre = random.choice(GENRES)
        episodes = random.choice([6, 8, 10, 12, 16, 16, 16, 20, 24, 32, 50])
        platform = random.choice(list(PLATFORMS.keys()))
        # 70% of the time use a "name" star, else a generic supporting lead
        actor = random.choice(actor_names) if random.random() < 0.7 else f"Actor {random.randint(100,999)}"
        actress = random.choice(actress_names) if random.random() < 0.7 else f"Actress {random.randint(100,999)}"
        rows.append(build_row(did, title, year, genre, episodes, platform, actor, actress))
        did += 1

    return rows


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(here, "..", "data")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.normpath(os.path.join(out_dir, "kdramas.csv"))

    rows = generate(5200)
    fields = list(rows[0].keys())
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    print(f"[OK] Wrote {len(rows):,} K-Drama records -> {out_path}")
    print(f"     Generated on {date.today().isoformat()} | columns: {', '.join(fields)}")


if __name__ == "__main__":
    main()
