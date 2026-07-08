import argparse
from pathlib import Path

# Import granular augmented tools that the agent will also receive
from tools_augmented import (
    get_snapshot_id,
    get_obligation_type_id,
    fetch_amount_millions,
    get_total_obligations_amount,
)


TARGET_DATE = "2017-12-30"
TARGET_TYPE_NAME = "capital purchase obligations"


def compute_percentage(part: int, total: int) -> str:
    """Return percentage as whole-number string like "18%"."""
    if total == 0:
        raise ValueError("Total amount cannot be zero when computing a percentage.")
    pct = round((part / total) * 100)
    return f"{pct}%"


def main(output_path: str):
    """Derive the requested percentage using ONLY the low-level augmented tools."""
    # Step 1. Resolve the internal snapshot_id for 2017-12-30.
    snapshot_id = get_snapshot_id(TARGET_DATE)
    if snapshot_id is None:
        raise RuntimeError(f"Snapshot for {TARGET_DATE} not found in DB.")

    # Step 2. Resolve the type_id for "capital purchase obligations".
    type_id = get_obligation_type_id(TARGET_TYPE_NAME)
    if type_id is None:
        raise RuntimeError("Obligation type 'capital purchase obligations' not found.")

    # Step 3. Fetch the amount (in millions) for that (type, snapshot) pair.
    capital_mn = fetch_amount_millions(type_id, snapshot_id)
    if capital_mn is None:
        raise RuntimeError("Amount for capital purchase obligations not found.")

    # Step 4. Retrieve the grand total contractual obligations for the snapshot.
    total_mn = get_total_obligations_amount(snapshot_id)
    if total_mn is None:
        raise RuntimeError("Total contractual obligations amount not found.")

    # Step 5. Compute the percentage.
    answer = compute_percentage(capital_mn, total_mn)

    # Step 6. Persist the answer.
    Path(output_path).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) to compute the requested percentage."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the answer will be written."
    )
    args = parser.parse_args()

    main(args.output)