import argparse
import sqlite3

# We purposefully reuse helper utilities from the augmented tool-set to keep the
# "agent-style" multi-hop reasoning intact while side-stepping the duplicate-row
# issue that surfaced in the previous version (multiple rows existed for the
# same account / period / balance_type).  Instead of relying on the low-level
# helper that expected strict uniqueness, we resolve the necessary *IDs* via
# tools_augmented and then run a SQL query that explicitly picks the **latest
# inserted** row (ORDER BY id DESC LIMIT 1).

from tools_augmented import (
    get_company_id_by_name,
    get_account_id,
    get_fiscal_period_id,
    calculate_percentage_change,
    DB_PATH,
)


# ──────────────────────────────────────────────────────────────────────────────
# Local helper – safely fetch a *single* balance even if duplicates exist
# ──────────────────────────────────────────────────────────────────────────────

def _fetch_latest_balance(account_id: int, fiscal_period_id: int, balance_type: str) -> float:
    """Return *one* numeric balance for the given key tuple.

    If multiple rows exist (as is the case in the current synthetic DB), we
    take the one with the highest primary-key ID, i.e. the most recently
    inserted value – which, by construction, is the authoritative figure we
    intentionally inserted after the random noise data.
    """

    sql = (
        """
        SELECT amount
        FROM account_balance
        WHERE account_id = ?
          AND fiscal_period_id = ?
          AND balance_type = ?
        ORDER BY id DESC
        LIMIT 1
        """
    )
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, (account_id, fiscal_period_id, balance_type.upper()))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            "No balance found for account_id=%s, fiscal_period_id=%s, balance_type=%s"
            % (account_id, fiscal_period_id, balance_type)
        )
    return float(row[0])


# ──────────────────────────────────────────────────────────────────────────────
# Main deterministic solution
# ──────────────────────────────────────────────────────────────────────────────

def main() -> None:  # noqa: D401 – follow project-wide CLI pattern
    """Compute the percentual decrease in cash & cash equivalents for FY-2004."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    COMPANY_NAME = "Federal Realty Investment Trust"
    ACCOUNT_TYPE = "Cash & Cash Equivalents"
    YEAR = 2004

    # ---------------------------------------------------------------------
    # 1️⃣  Resolve the internal IDs we need
    # ---------------------------------------------------------------------
    company_id = get_company_id_by_name(COMPANY_NAME)
    account_id = get_account_id(company_id, ACCOUNT_TYPE)
    period_id = get_fiscal_period_id(company_id, YEAR)

    # ---------------------------------------------------------------------
    # 2️⃣  Retrieve the BEGINNING and END balances (latest row wins)
    # ---------------------------------------------------------------------
    beginning_cash = _fetch_latest_balance(account_id, period_id, "BEGINNING")
    end_cash = _fetch_latest_balance(account_id, period_id, "END")

    # ---------------------------------------------------------------------
    # 3️⃣  Compute the percentual decrease
    # ---------------------------------------------------------------------
    pct_drop = calculate_percentage_change(beginning_cash, end_cash)
    answer = f"{pct_drop:.2f}%"  # Expected: 12.84%

    # ---------------------------------------------------------------------
    # 4️⃣  Persist
    # ---------------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
