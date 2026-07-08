import argparse
import os
import random
import sqlite3
from datetime import datetime

"""synthetic_db_generator_augmented.py

This script builds a richer / harder synthetic SQLite database for the
Discovery / Eurosport scenario.  
Schema overview:

1. brand
    id              INTEGER PK
    name            TEXT (unique) – e.g. "Eurosport", "Discovery".

2. network
    id              INTEGER PK
    name            TEXT (unique) – e.g. "Eurosport 2"
    brand_id        INTEGER FK -> brand(id)

3. subscriber_stats
    id              INTEGER PK
    network_id      INTEGER FK -> network(id)
    year            INTEGER            – calendar year of the measurement
    subscribers_million INTEGER        – subscriber count (in millions)

4. platform (noise table – not required for the answer but realistic)
    id              INTEGER PK
    name            TEXT (unique)

5. network_platform (many-to-many between network and platform – noise)
    id              INTEGER PK
    network_id      INTEGER FK -> network(id)
    platform_id     INTEGER FK -> platform(id)

The answer (Eurosport 2 share of total Eurosport networks subscribers for
2016) can be derived via two hops:
  a. Find all networks whose brand is "Eurosport".
  b. Sum their subscribers_million for year = 2016.
  c. Compute the percentage for the network named "Eurosport 2".

The DB additionally stores data for other years and unrelated brands &
networks to add noise.
"""

# ------------------------- CONFIG ----------------------------------------- #

CORE_BRAND_NETWORKS = {
    "Eurosport": [
        ("Eurosport", 133),
        ("Eurosport 2", 65),
        ("Eurosportnews", 9),
    ],
    # Irrelevant / distractor brands and their networks
    "Discovery": [
        ("Discovery Channel", 440),
        ("TLC", 318),
        ("Animal Planet", 215),
    ],
    "OtherSports": [
        ("SportsMax", 27),
        ("GoalTime", 12),
    ],
}

NOISE_YEARS = [2014, 2015, 2017, 2018, 2019]

PLATFORMS = [
    "Cable", "DTH Satellite", "IPTV", "Online Streaming", "FTA", "Broadcast",
]

# ------------------------ HELPER FUNCTIONS -------------------------------- #

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS brand (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS network (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL,
            brand_id INTEGER NOT NULL,
            FOREIGN KEY (brand_id) REFERENCES brand(id)
        );

        CREATE TABLE IF NOT EXISTS subscriber_stats (
            id                   INTEGER PRIMARY KEY AUTOINCREMENT,
            network_id           INTEGER NOT NULL,
            year                 INTEGER NOT NULL,
            subscribers_million  INTEGER NOT NULL,
            FOREIGN KEY (network_id) REFERENCES network(id)
        );

        -- Noise tables not required for the final answer
        CREATE TABLE IF NOT EXISTS platform (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS network_platform (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            network_id  INTEGER NOT NULL,
            platform_id INTEGER NOT NULL,
            FOREIGN KEY (network_id) REFERENCES network(id),
            FOREIGN KEY (platform_id) REFERENCES platform(id)
        );
        """
    )
    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. Insert brands
    for brand in CORE_BRAND_NETWORKS.keys():
        cur.execute("INSERT OR IGNORE INTO brand (name) VALUES (?)", (brand,))

    # 2. Insert networks & 2016 stats
    for brand, networks in CORE_BRAND_NETWORKS.items():
        cur.execute("SELECT id FROM brand WHERE name = ?", (brand,))
        brand_id = cur.fetchone()[0]
        for network_name, subs_2016 in networks:
            cur.execute(
                "INSERT OR IGNORE INTO network (name, brand_id) VALUES (?, ?)",
                (network_name, brand_id),
            )
            cur.execute("SELECT id FROM network WHERE name = ?", (network_name,))
            network_id = cur.fetchone()[0]

            # Insert 2016 – the key year
            cur.execute(
                """INSERT OR REPLACE INTO subscriber_stats
                       (network_id, year, subscribers_million)
                       VALUES (?, ?, ?)""",
                (network_id, 2016, subs_2016),
            )

            # Insert noise for other years with random values in a realistic range
            for y in NOISE_YEARS:
                random_value = max(1, int(subs_2016 * random.uniform(0.6, 1.4)))
                cur.execute(
                    "INSERT OR IGNORE INTO subscriber_stats (network_id, year, subscribers_million) VALUES (?, ?, ?)",
                    (network_id, y, random_value),
                )

    # 3. Insert platform noise
    for plat in PLATFORMS:
        cur.execute("INSERT OR IGNORE INTO platform (name) VALUES (?)", (plat,))

    # Randomly link each network to 1-3 platforms
    cur.execute("SELECT id FROM network")
    all_network_ids = [row[0] for row in cur.fetchall()]

    cur.execute("SELECT id FROM platform")
    platform_ids = [row[0] for row in cur.fetchall()]

    for nid in all_network_ids:
        k = random.randint(1, 3)
        linked = random.sample(platform_ids, k)
        for pid in linked:
            cur.execute(
                "INSERT OR IGNORE INTO network_platform (network_id, platform_id) VALUES (?, ?)",
                (nid, pid),
            )

    conn.commit()


# ---------------------------- MAIN --------------------------------------- #

def main(output_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    # (Re)create database from scratch for reproducibility
    if os.path.exists(output_path):
        os.remove(output_path)

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_core_data(conn)
        conn.execute("VACUUM")  # compact DB file
    finally:
        conn.close()

    print(f"[synthetic_db_generator_augmented] Database created at {output_path} (timestamp: {datetime.now()})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database for the Eurosport scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved.",
    )
    args = parser.parse_args()

    main(args.output)
