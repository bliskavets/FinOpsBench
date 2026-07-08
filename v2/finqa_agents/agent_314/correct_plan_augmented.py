import argparse
from pathlib import Path

# -------------------------------------------------------------
# Ensure the *augmented* DB is present before we call any tools
# -------------------------------------------------------------
import synthetic_db_generator_augmented as db_gen

from tools_augmented import (
    DB_PATH,
    get_asset_type_id,
    get_fx_impact,
    get_ending_aum,
    calculate_percentage,
    format_percentage,
)


def _ensure_augmented_db() -> None:
    """Create the augmented SQLite DB **iff** it does not exist yet."""
    if not Path(DB_PATH).exists():
        db_gen.build_db(DB_PATH)


# -------------------------------------------------------------
# Main logic that follows a multi-hop reasoning chain           
# -------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute what percent change the FX impact had on the 2014 "
            "multi-asset AUM value – using the AUGMENTED schema & tools."
        )
    )
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    # 1️⃣  Make sure the DB exists
    _ensure_augmented_db()

    # 2️⃣  Resolve the primary key for the human-readable asset type name
    asset_type_name = "multi_asset"
    asset_type_id = get_asset_type_id(asset_type_name)
    if asset_type_id is None:
        raise RuntimeError(f"Asset type '{asset_type_name}' not found in database.")

    # 3️⃣  Fetch the two numeric components required for the percentage
    year = 2014
    fx_impact = get_fx_impact(year, asset_type_id)
    ending_aum = get_ending_aum(year, asset_type_id)

    if fx_impact is None or ending_aum is None:
        raise RuntimeError("Required data missing from database; check generator script.")

    # 4️⃣  Calculate the contribution in percentage terms
    pct_value = calculate_percentage(fx_impact, ending_aum)

    # 5️⃣  Format exactly as expected (single decimal place, trailing % sign)
    answer = format_percentage(pct_value, decimals=1)

    # 6️⃣  Persist result for the evaluation harness
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
