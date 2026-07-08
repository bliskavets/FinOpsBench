import argparse
import os
import sqlite3
from datetime import date


# --------------------------------------------------------------------------------------
# Synthetic Database Generator – Augmented Version
# --------------------------------------------------------------------------------------
# The goal of this generator is to build a more elaborate schema that still contains the
# minimal factual breadcrumb-trail required to answer the target question:
#    "What is the total value of granted shares of Everest Re during 2015, in millions?"
#
# Compared to the initial (step-2) database this augmented version introduces multiple
# inter-related tables, extra companies, extra years and several irrelevant columns so
# that the path from *question* → *data* → *answer* spans several hops.
#
#   companies ────┐
#                 │ 1 ──► many
#   award_programs ──┐
#                    │ 1 ──► many
#   award_grants ──┐
#                  │ 1 ──► many
#   award_valuations
#
# "Everest Re" is stored as a company; its 2015 PSU grant is stored in award_grants and
# valued in award_valuations.  Numerous decoy rows are injected for other companies and
# for other valuation types so that an agent must choose the correct filters.
# --------------------------------------------------------------------------------------

def create_augmented_finance_db(db_path: str):
    # Start fresh for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    con = sqlite3.connect(db_path)
    cur = con.cursor()

    # Enable foreign-keys
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Schema definitions
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE companies (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            legal_name      TEXT UNIQUE NOT NULL,
            ticker          TEXT,
            sector          TEXT
        );

        CREATE TABLE award_programs (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL REFERENCES companies(id),
            program_name    TEXT NOT NULL,
            award_type      TEXT NOT NULL   -- e.g. PSU, RSU, Option
        );

        CREATE TABLE award_grants (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            program_id      INTEGER NOT NULL REFERENCES award_programs(id),
            grant_year      INTEGER NOT NULL,
            grant_date      TEXT NOT NULL,      -- ISO date
            shares_granted  INTEGER NOT NULL
        );

        CREATE TABLE award_valuations (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            grant_id            INTEGER NOT NULL REFERENCES award_grants(id),
            valuation_date      TEXT NOT NULL,
            valuation_type      TEXT NOT NULL,      -- e.g. GrantDate, QuarterEnd
            fair_value_per_share REAL NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Helper lambdas
    # ------------------------------------------------------------------
    add_company = lambda name, ticker, sector: cur.execute(
        "INSERT INTO companies (legal_name, ticker, sector) VALUES (?,?,?);",
        (name, ticker, sector),
    ).lastrowid

    add_program = lambda cid, name, atype: cur.execute(
        "INSERT INTO award_programs (company_id, program_name, award_type) VALUES (?,?,?);",
        (cid, name, atype),
    ).lastrowid

    add_grant = lambda pid, yr, dt, shares: cur.execute(
        "INSERT INTO award_grants (program_id, grant_year, grant_date, shares_granted) VALUES (?,?,?,?);",
        (pid, yr, dt, shares),
    ).lastrowid

    add_valuation = lambda gid, vdate, vtype, fv: cur.execute(
        "INSERT INTO award_valuations (grant_id, valuation_date, valuation_type, fair_value_per_share) VALUES (?,?,?,?);",
        (gid, vdate, vtype, fv),
    )

    # ------------------------------------------------------------------
    # Populate data – include multiple companies so the DB looks realistic.
    # ------------------------------------------------------------------

    # 1. Everest Re Group, Ltd.
    everest_id = add_company("Everest Re Group, Ltd.", "RE", "Insurance")

    #   PSU programs for Everest Re
    everest_psu14 = add_program(everest_id, "2014 Long-Term PSU Plan", "PSU")
    everest_psu15 = add_program(everest_id, "2015 Long-Term PSU Plan", "PSU")

    #   Grants under the programs ---------------------------------------------------
    # 2014 grant (decoy – not relevant for answer)
    g14 = add_grant(everest_psu14, 2014, "2014-01-15", 15000)
    add_valuation(g14, "2014-01-15", "GrantDate", 160.00)
    # additional post-grant valuation noise
    add_valuation(g14, "2014-12-31", "YearEnd", 170.42)

    # 2015 grant (THE relevant record)
    g15 = add_grant(everest_psu15, 2015, "2015-01-16", 10705)
    add_valuation(g15, "2015-01-16", "GrantDate", 178.84)  # <— used for answer
    # extra noise valuations
    add_valuation(g15, "2015-06-30", "QuarterEnd", 185.10)
    add_valuation(g15, "2015-12-31", "YearEnd", 190.25)

    # Another irrelevant 2016 grant
    g16 = add_grant(everest_psu15, 2016, "2016-01-20", 12000)
    add_valuation(g16, "2016-01-20", "GrantDate", 190.50)

    # 2. Add a few other companies with their own programs to create decoys
    companies_info = [
        ("Alpha Casualty Corp.", "ALPC", "Insurance"),
        ("Beta Risk Partners", "BRP", "Reinsurance"),
        ("Gamma Holdings", "GH", "Finance"),
    ]

    for cname, ticker, sector in companies_info:
        cid = add_company(cname, ticker, sector)
        # Each company gets two random PSU programs and option programs
        psu_p = add_program(cid, "2015 Executive PSU Plan", "PSU")
        opt_p = add_program(cid, "2015 Stock Option Plan", "Option")

        # A couple of grants for each
        g_a = add_grant(psu_p, 2015, "2015-02-01", 8000)
        add_valuation(g_a, "2015-02-01", "GrantDate", 75.00)
        add_valuation(g_a, "2015-12-31", "YearEnd", 85.00)

        g_b = add_grant(opt_p, 2015, "2015-02-01", 50000)
        add_valuation(g_b, "2015-02-01", "GrantDate", 12.75)

    # Commit all inserts and close connection
    con.commit()
    con.close()


# --------------------------------------------------------------------------------------
# Entry-point CLI
# --------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for generated SQLite file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_finance_db(args.output)


if __name__ == "__main__":
    main()
