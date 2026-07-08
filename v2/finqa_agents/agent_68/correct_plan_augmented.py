import argparse
from tools_augmented import (
    resolve_item_alias,
    amount_millions,
    difference_millions,
)


# ---------------------------------------------------------------------------
# Helper that encapsulates the multi-step reasoning chain needed to derive the
# requested year-over-year change.
# ---------------------------------------------------------------------------

def compute_change_in_carrying_amount() -> int:
    """Return the change (in millions of USD) in the *carrying amount reported on
    the consolidated balance sheet* from 2007 to 2008.

    The calculation follows these conceptual steps:
    1. Determine the canonical database label for the financial item of interest
       (we purposely start with an alias to demonstrate alias resolution).
    2. Fetch the audited, consolidated carrying-amount figures for both 2007
       and 2008.
    3. Compute the arithmetic difference *2008 − 2007* using the dedicated
       helper so that the arithmetic hop is explicit.
    """
    # Step 1: Resolve the alias to the canonical item name stored in the DB.
    canonical_item_name = resolve_item_alias("Carrying Amount (Consolidated)")

    # Step 2: Fetch audited figures for the *consolidated* reporting unit.
    consolidated_unit = "Citigroup – Consolidated"
    amount_2008 = amount_millions(canonical_item_name, consolidated_unit, 2008)
    amount_2007 = amount_millions(canonical_item_name, consolidated_unit, 2007)

    # Step 3: Compute the year-over-year change.
    change_value = difference_millions(amount_2008, amount_2007)
    return change_value


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main(output_path: str):
    change = compute_change_in_carrying_amount()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(change))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the change in carrying amount (2008 vs 2007) using augmented tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the computed answer will be written.",
    )
    args = parser.parse_args()

    main(args.output)
