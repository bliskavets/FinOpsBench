import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Local imports – our DB builder and the high-level tools the agent will use
# ---------------------------------------------------------------------------
import synthetic_db_generator  # we will call *build_db* defensively
from tools import (
    DB_PATH,  # path where the tiny SQLite DB is expected to live
    get_fx_impact_for_asset,
    get_ending_aum_for_asset,
    calculate_percentage,
    format_percentage,
)

# ---------------------------------------------------------------------------
# Helper – ensure the database *actually exists* before the tool calls run
# ---------------------------------------------------------------------------

def _ensure_database() -> None:
    """Create the synthetic DB **iff** it is missing.

    The earlier failure was caused by calling the tools *before* the SQLite
    file had been generated, which meant every SELECT returned *None*.
    This helper checks for the DB file on disk and invokes the DB generator
    only when needed.  (Idempotent: running it when the DB already exists is
    a no-op.)
    """
    if not Path(DB_PATH).exists():
        # The DB hasn't been built yet – create it now.
        synthetic_db_generator.build_db(DB_PATH)


# ---------------------------------------------------------------------------
# Main – follow the same logical plan, but guard against missing DB
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the FX-impact percentage for 2014 multi-asset AUM."
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer text.")
    args = parser.parse_args()

    # 1️⃣  Make sure the database is in place ----------------------------------
    _ensure_database()

    # 2️⃣  Pull the raw figures through the *public* tool interface -------------
    fx_impact = get_fx_impact_for_asset(year=2014, asset_type="multi_asset")
    ending_aum = get_ending_aum_for_asset(year=2014, asset_type="multi_asset")

    if fx_impact is None or ending_aum is None:
        raise RuntimeError(
            "Required data not found in database – check synthetic_db_generator.py."
        )

    # 3️⃣  Convert to percentage -------------------------------------------------
    pct_value = calculate_percentage(numerator=fx_impact, denominator=ending_aum)

    # 4️⃣  Pretty-print in the expected format ----------------------------------
    answer = format_percentage(pct_value, decimals=1)

    # 5️⃣  Persist the answer so the evaluation harness can pick it up ----------
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
