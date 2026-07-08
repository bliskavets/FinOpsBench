import sqlite3, argparse, os, random, datetime, string

# ---------------------------------------------------------------------------
# AUGMENTED SYNTHETIC DATABASE GENERATOR
# ---------------------------------------------------------------------------
# The goal of this augmented generator is to create a substantially richer
# schema that still contains, *somewhere inside*, the exact data required to
# compute the percentage of owned route-miles for Union Pacific Corporation
# (UPC) in fiscal year 2017 (total = 32 122, owned = 26 042).  A number of
# extra entities, relationships and years are introduced to force an agent to
# navigate a multi-hop path while avoiding tempting but irrelevant rows.
# ---------------------------------------------------------------------------

COMPANIES = [
    # (name, ticker)
    ("Union Pacific Corporation", "UNP"),  # id 1 – our target
    ("Burlington Northern Santa Fe LLC", "BNSF"),
    ("CSX Corporation", "CSX"),
    ("Norfolk Southern Corporation", "NSC"),
    ("Canadian National Railway", "CNI"),
]

# Helper to fabricate semi-realistic numbers for decoy data ------------------

def fabricate_stats(base_total: int):
    """Return a (total, owned) pair that looks plausible but is random."""
    owned = random.randint(int(base_total * 0.6), int(base_total * 0.9))
    return base_total, owned

# ---------------------------------------------------------------------------
# DATABASE CREATION LOGIC
# ---------------------------------------------------------------------------

def create_database(db_path: str):
    # Start fresh on each run ------------------------------------------------
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1.  Companies table ----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL,
            ticker       TEXT UNIQUE NOT NULL,
            isin         TEXT UNIQUE
        );
        """
    )

    # 2.  Networks – a company can own several named networks ---------------
    cur.execute(
        """
        CREATE TABLE rail_networks (
            network_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id   INTEGER NOT NULL,
            network_name TEXT NOT NULL,
            region       TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )

    # 3.  Annual mileage statistics per network -----------------------------
    cur.execute(
        """
        CREATE TABLE network_route_stats (
            stats_id             INTEGER PRIMARY KEY AUTOINCREMENT,
            network_id           INTEGER NOT NULL,
            fiscal_year          INTEGER NOT NULL,
            total_route_miles    INTEGER NOT NULL,
            owned_route_miles    INTEGER NOT NULL,
            updated_at           TEXT          NOT NULL,
            FOREIGN KEY (network_id) REFERENCES rail_networks(network_id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate the tables
    # ---------------------------------------------------------------------

    # Insert companies -------------------------------------------------------
    for name, ticker in COMPANIES:
        isin = "US" + "".join(random.choices(string.digits, k=10))
        cur.execute(
            "INSERT INTO companies (name, ticker, isin) VALUES (?, ?, ?);",
            (name, ticker, isin),
        )

    # Map company name to id for convenience ---------------------------------
    cur.execute("SELECT company_id, name FROM companies;")
    company_map = {row[1]: row[0] for row in cur.fetchall()}

    # Insert networks – give each company between 1-3 networks --------------
    regions = [
        "Pacific", "Midwest", "Eastern", "Southwest", "Gulf Coast",
        "Mountain", "Great Plains",
    ]
    network_ids_by_company = {}
    for comp_name, comp_id in company_map.items():
        num_networks = random.randint(1, 3)
        nets_for_company = []
        for i in range(num_networks):
            net_name = f"{comp_name.split()[0]} Network {i+1}"
            region = random.choice(regions)
            cur.execute(
                "INSERT INTO rail_networks (company_id, network_name, region) VALUES (?, ?, ?);",
                (comp_id, net_name, region),
            )
            nets_for_company.append(cur.lastrowid)
        network_ids_by_company[comp_id] = nets_for_company

    # Determine the "true" network id that contains the UPC statistics ------
    upc_id = company_map["Union Pacific Corporation"]
    target_network_id = network_ids_by_company[upc_id][0]  # choose its first

    # Insert stats for multiple fiscal years for every network --------------
    years = list(range(2014, 2021))
    now_iso = datetime.datetime.utcnow().isoformat()
    for comp_id, net_ids in network_ids_by_company.items():
        for net_id in net_ids:
            for yr in years:
                # By default fabricate bogus statistics
                total, owned = fabricate_stats(random.randint(10_000, 35_000))

                # Overwrite with the TRUE numbers exactly once --------------
                if net_id == target_network_id and yr == 2017:
                    total, owned = 32_122, 26_042  # truth embedded here

                cur.execute(
                    """
                    INSERT INTO network_route_stats (
                        network_id, fiscal_year, total_route_miles,
                        owned_route_miles, updated_at)
                    VALUES (?, ?, ?, ?, ?);
                    """,
                    (net_id, yr, total, owned, now_iso),
                )

    # Commit & close ---------------------------------------------------------
    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entrypoint -------------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be stored",
    )
    args = parser.parse_args()

    # Ensure reproducibility when desired via env var -----------------------
    seed_env = os.getenv("SYNTHETIC_FINANCE_SEED")
    if seed_env is not None:
        random.seed(int(seed_env))

    create_database(args.output)


if __name__ == "__main__":
    main()
