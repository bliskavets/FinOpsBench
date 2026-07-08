import argparse
import os
import random
import sqlite3
from datetime import datetime

# ---------------------------------------------------------------------------
# Synthetic data reflecting (and expanding upon) the figures buried in the
# original markdown table.  The guiding constraint is that the 2019 totals for
# owned + leased space MUST match those numbers so that the correct answer
# remains derivable.  Everything else is pure noise intended to increase the
# state-space an agent must navigate.
# ---------------------------------------------------------------------------
_FISCAL_YEARS = [2017, 2018, 2019, 2020]  # we will only align 2019 to truth
_CATEGORIES = ["owned", "leased", "vacant", "under_construction"]

# 2019 ground-truth figures (in thousands of square feet) pulled directly from
# the markdown table.
_US_OWNED_2019 = 4530
_US_LEASED_2019 = 1037
_WORLD_OWNED_2019 = 6947
_WORLD_LEASED_2019 = 2378
_OTHER_OWNED_2019 = _WORLD_OWNED_2019 - _US_OWNED_2019  # 2 417
_OTHER_LEASED_2019 = _WORLD_LEASED_2019 - _US_LEASED_2019  # 1 341

# A fixed list of non-US countries appearing elsewhere in the scenario text or
# added for extra distraction.
_OTHER_COUNTRIES = [
    "Israel",
    "Germany",
    "Taiwan",
    "Italy",
    "Singapore",
    "China",
    "India",
    "Korea",
    "Japan",
    "United Kingdom",
]

# Pre-computed split for each country so that the sums across OTHER match the
# markdown totals.  Values were tuned by hand.
_OTHER_COUNTRY_SPLIT = {
    "Israel":          (228, 122),
    "Germany":         (260, 140),
    "Taiwan":          (363, 237),
    "Italy":           (163,  87),
    "Singapore":       (195, 105),
    "China":           (325, 175),
    "India":           (143,  77),
    "Korea":           (260, 140),
    "Japan":           (228, 122),
    "United Kingdom":  (252, 136),
}
assert sum(v[0] for v in _OTHER_COUNTRY_SPLIT.values()) == _OTHER_OWNED_2019
assert sum(v[1] for v in _OTHER_COUNTRY_SPLIT.values()) == _OTHER_LEASED_2019

# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _remove_if_exists(path: str):
    if os.path.exists(path):
        os.remove(path)


def _random_sqft(base: int, jitter: int = 200):
    """Return a pseudo-random but deterministic (per session) square-foot value
    centred on *base* with ±*jitter* variation.  Used to populate decoy years
    and categories so that the 2019 figures don’t stand out as the only
    data points.
    """
    return max(10, int(random.gauss(base, jitter)))


# ---------------------------------------------------------------------------
# Database creation logic
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str):
    _remove_if_exists(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Main fact table – denormalised on purpose so that agents cannot solve the
    # task with a single naïve “give me the two cells I need” type query.
    cur.execute(
        """
        CREATE TABLE property_square_feet (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            country         TEXT NOT NULL,
            category        TEXT NOT NULL,           -- owned / leased / ...
            fiscal_year     INTEGER NOT NULL,
            square_feet_ksf REAL    NOT NULL        -- thousands of sq ft
        );
        """
    )

    # 1) Insert the authoritative 2019 data.
    records = []

    # United States – only owned & leased.  No aggregate ‘total’ row exists in
    # the DB; it must be derived via tooling.
    records.append(("United States", "owned",  2019, _US_OWNED_2019))
    records.append(("United States", "leased", 2019, _US_LEASED_2019))

    # Other countries.
    for country, (owned_val, leased_val) in _OTHER_COUNTRY_SPLIT.items():
        records.append((country, "owned",  2019, owned_val))
        records.append((country, "leased", 2019, leased_val))

    # 2) Populate decoy years (2017, 2018, 2020) and extra categories to make
    #     the search space noisier.  The figures are randomised but consistent
    #     per run thanks to *random.seed*.
    random.seed(42)  # deterministic noise

    all_countries = ["United States"] + _OTHER_COUNTRIES
    extra_categories = [c for c in _CATEGORIES if c not in ("owned", "leased")]

    for yr in _FISCAL_YEARS:
        if yr == 2019:
            continue  # already handled truth year
        for country in all_countries:
            base = 300 if country != "United States" else 1000
            for cat in _CATEGORIES:
                sqft = _random_sqft(base)
                records.append((country, cat, yr, sqft))

    # Insert everything in one go.
    cur.executemany(
        "INSERT INTO property_square_feet (country, category, fiscal_year, square_feet_ksf) "
        "VALUES (?, ?, ?, ?);",
        records,
    )

    # Ancillary lookup table for added realism (not used by the canonical plan,
    # but potential red-herring for naïve agents).
    cur.execute(
        """
        CREATE TABLE regions (
            country TEXT PRIMARY KEY,
            region  TEXT NOT NULL
        );
        """
    )
    for country in all_countries:
        region = "North America" if country == "United States" else "International"
        cur.execute("INSERT INTO regions (country, region) VALUES (?, ?);", (country, region))

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI wrapper – the evaluation harness will invoke this file with
#               `--output synthetic_finance.db`
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored",
    )
    args = parser.parse_args()

    start = datetime.now()
    create_augmented_db(args.output)
    elapsed = (datetime.now() - start).total_seconds()
    print(f"[synthetic_db_generator_augmented] Database created at '{args.output}' (elapsed: {elapsed:.2f}s)")


if __name__ == "__main__":
    main()
