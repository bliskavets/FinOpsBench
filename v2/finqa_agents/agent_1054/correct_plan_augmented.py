import argparse
import os
from pathlib import Path

# Ensure the augmented DB exists *before* importing any tools that rely on it.
# This avoids OperationalError: no such table: ...
DB_PATH = "synthetic_finance_augmented.db"

if not Path(DB_PATH).exists():
    # Lazily build the augmented DB on first use
    try:
        import synthetic_db_generator_augmented as db_gen
    except ImportError as exc:
        raise ImportError("synthetic_db_generator_augmented.py must be present in PYTHONPATH") from exc

    # The generator's main() creates the full schema & populates data.
    db_gen.main(DB_PATH)

# ---------------------------------------------------------------------------
# With the DB in place we can safely import the tool layer.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions_by_acquirer,
    get_asset_id_in_acquisition,
    get_asset_value_thousands,
    get_asset_useful_life_years,
    compute_straight_line_amortisation,
)


def compute_yearly_trademark_amortisation_marketo() -> str:
    """Return yearly amortisation expense for Marketo trademarks (in $000)."""

    # 1️⃣  Acquisitions by Adobe
    acquisitions = list_acquisitions_by_acquirer("Adobe Inc.")

    # 2️⃣  Locate the Marketo transaction
    marketo_acq_id = next(
        (acq["acquisition_id"] for acq in acquisitions if acq["target_name"].lower() == "marketo"),
        None,
    )
    if marketo_acq_id is None:
        raise RuntimeError("Marketo acquisition not found for Adobe Inc.")

    # 3️⃣  Identify the trademarks asset for that acquisition
    trademark_asset_id = get_asset_id_in_acquisition(marketo_acq_id, "trademark")
    if trademark_asset_id is None:
        raise RuntimeError("Trademark asset not found within Marketo acquisition.")

    # 4️⃣  Retrieve value and useful life
    value_thousands = get_asset_value_thousands(trademark_asset_id)
    useful_life_years = get_asset_useful_life_years(trademark_asset_id)

    # 5️⃣  Straight-line amortisation
    yearly_expense_thousands = compute_straight_line_amortisation(
        value_thousands, useful_life_years
    )

    # 6️⃣  Return as plain integer string
    return str(yearly_expense_thousands)


def main():
    return compute_yearly_trademark_amortisation_marketo()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the yearly amortisation expense for Marketo trademarks (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w") as f:
        f.write(answer)
