import argparse
from typing import List

# Import the publicly-exposed helper tools built in step 3
from tools import (
    list_acquisitions,
    get_total_intangible_value,
    get_intangible_categories,
    get_intangible_value,
)

def pick_target_acquisition(acqs: List[str]) -> str:
    """Return the name of the acquisition that contains customer-relationship intangibles.

    The current synthetic database only stores a single acquisition (Sigma-C), but
    the logic below is generic enough to survive once additional acquisitions are
    inserted in later, augmented versions of the database.
    """
    for name in acqs:
        categories = [cat.lower() for cat in get_intangible_categories(name)]
        if "customer relationships" in categories:
            return name  # Found a match.
    raise RuntimeError("No acquisition with a 'Customer Relationships' category found.")

def compute_percentage(acquisition_name: str) -> int:
    """Compute the integer percentage that customer-relationship intangibles represent
    of the total acquired intangibles for *acquisition_name*. The result is rounded
    to the nearest whole percent (standard round-half-up behaviour).
    """
    customer_val = get_intangible_value(acquisition_name, "Customer Relationships")
    total_intangibles = get_total_intangible_value(acquisition_name)
    percentage = round(customer_val / total_intangibles * 100)
    return int(percentage)

def main():
    parser = argparse.ArgumentParser(description="Correct plan – compute requested percentage using toolkit.")
    parser.add_argument("--output", required=True, help="Path where the answer should be written.")
    args = parser.parse_args()

    # 1) Identify the relevant acquisition.
    acquisition_name = pick_target_acquisition(list_acquisitions())

    # 2) Compute percentage.
    pct = compute_percentage(acquisition_name)

    # 3) Persist answer as a string with the percentage sign, e.g. "32%".
    answer_str = f"{pct}%"
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)

if __name__ == "__main__":
    main()
