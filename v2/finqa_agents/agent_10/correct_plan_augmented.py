import argparse
import os

from synthetic_db_generator_augmented import create_augmented_db
from tools_augmented import (
    DB_PATH,
    resolve_plan_identifier,
    fetch_plan_assets,
    calculate_difference,
)


def main() -> None:
    """Deterministically compute the change in net assets from 2007 → 2008
    for the General Mills Savings Plan using only the *augmented* tool layer.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Ensure the augmented database exists so tool-calls succeed.
    # ------------------------------------------------------------------
    if not os.path.exists(DB_PATH):
        create_augmented_db(DB_PATH)

    # ------------------------------------------------------------------
    # 1️⃣  Resolve the internal plan-ID from a human identifier
    # ------------------------------------------------------------------
    plan_identifier = "General Mills Savings Plan"
    plan_id = resolve_plan_identifier(plan_identifier)

    # ------------------------------------------------------------------
    # 2️⃣  Pull the net-asset figures for the two fiscal years
    # ------------------------------------------------------------------
    assets_2008 = fetch_plan_assets(plan_id, 2008)
    assets_2007 = fetch_plan_assets(plan_id, 2007)

    # ------------------------------------------------------------------
    # 3️⃣  Compute the year-over-year change
    # ------------------------------------------------------------------
    change = calculate_difference(assets_2008, assets_2007)

    # ------------------------------------------------------------------
    # 4️⃣  Persist answer (plain string)
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(change))


if __name__ == "__main__":
    main()
