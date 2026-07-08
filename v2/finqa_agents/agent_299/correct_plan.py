import argparse
from tools import (
    list_available_debt_labels,
    get_debt_amount,
    compute_percentage,
)

TARGET_LABELS = {
    "total_maturities": None,  # will hold the numeric amount
    "senior_notes_payable_and_other_debt": None,
}


def fetch_required_amounts():
    """Locate the two required debt entries and return their amounts."""
    # 1) Discover what labels exist in DB (illustrates one-hop usage of a helper tool)
    available_labels = list_available_debt_labels()

    # 2) Identify which of those correspond to the ones we need (case-insensitive)
    for label in available_labels:
        key_normalised = label.lower().replace(" ", "_")
        if key_normalised in TARGET_LABELS:
            TARGET_LABELS[key_normalised] = get_debt_amount(label)

    # Ensure we found both amounts
    if None in TARGET_LABELS.values():
        missing = [k for k, v in TARGET_LABELS.items() if v is None]
        raise ValueError(f"Could not locate required labels in DB: {missing}")

    return (
        TARGET_LABELS["total_maturities"],
        TARGET_LABELS["senior_notes_payable_and_other_debt"],
    )


def derive_answer() -> str:
    """Compute the desired percentage answer string (e.g., '99.6%')."""
    total_maturities, senior_notes = fetch_required_amounts()
    return compute_percentage(total_maturities, senior_notes, decimals=1)


def main():
    parser = argparse.ArgumentParser(description="Derive the answer using provided tools")
    parser.add_argument("--output", required=True, help="Path where the answer should be written")
    args = parser.parse_args()

    answer = derive_answer()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
