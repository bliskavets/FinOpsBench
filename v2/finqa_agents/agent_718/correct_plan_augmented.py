import argparse
from pathlib import Path
from typing import List

# Import the public tools made available to the agent layer
from tools_augmented import (
    list_acquisitions,
    list_intangible_categories,
    get_ppa_item_value,
    get_useful_life,
    compute_annual_amortization,
)


TARGET_CATEGORIES = {"customer-related", "network location"}


def locate_relevant_acquisition() -> str:
    """Return the *name* of the acquisition that contains BOTH target categories."""

    for acq in list_acquisitions():
        cats: List[str] = list_intangible_categories(acq)
        if TARGET_CATEGORIES.issubset(set(cats)):
            return acq  # we found the Ghana Joint Venture in the seeded data

    raise RuntimeError("No acquisition contains both required intangible categories.")


def main(output_path: str):
    # Step 1 – identify the correct acquisition (should be the Ghana JV)
    acquisition_name: str = locate_relevant_acquisition()

    # Step 2 – obtain the *combined* intangible-assets carrying amount from the PPA
    # This figure is stored in THOUSANDS; the helper already converts to millions.
    total_intangibles_millions: float = get_ppa_item_value(
        acquisition_name, "intangible assets"
    )

    # Step 3 – retrieve the applicable useful life (20 years straight-line)
    useful_life_years: int = get_useful_life("customer-related")

    # Step 4 – compute annual amortisation using the public arithmetic helper
    annual_amort_millions: float = compute_annual_amortization(
        total_intangibles_millions, useful_life_years
    )

    # Step 5 – format answer with a single decimal place (e.g. "5.8")
    answer_str: str = f"{annual_amort_millions:.1f}"

    # Persist answer
    Path(output_path).write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the annual amortization expense for customer-related and network-location intangibles."
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer string.")
    args = parser.parse_args()

    main(args.output)