import argparse
from typing import List

# Import augmented toolset
from tools_augmented import (
    list_award_types,
    list_years_for_award_type,
    get_intrinsic_value_bln,
)

TARGET_YEARS = {2016, 2015, 2014}


def pick_relevant_award_type(award_types: List[str]) -> str:
    """Select the award type that combines *incentive* awards **and**
    *restricted share* unit awards.  We assume the correct type name contains
    **both** substrings 'incentive' and 'restricted'.
    """
    for name in award_types:
        if "incentive" in name.lower() and "restricted" in name.lower():
            return name
    raise RuntimeError("Could not locate the relevant award type.")


def compute_total() -> float:
    # 1️⃣  Identify the proper award category
    award_type = pick_relevant_award_type(list_award_types())

    # 2️⃣  Discover which years have disclosures for that type
    available_years = list_years_for_award_type(award_type)

    # 3️⃣  Keep only 2016-2014 (inclusive) as required by the question
    years_of_interest = [yr for yr in available_years if yr in TARGET_YEARS]

    # 4️⃣  Sum the intrinsic values (already expressed in *billions*)
    total = sum(get_intrinsic_value_bln(award_type, yr) for yr in years_of_interest)
    return total


def format_as_10k_style(value: float) -> str:
    """Return a numeric string without a leading zero for values between –1 and 1."""
    txt = f"{value:.10g}"
    return txt[1:] if txt.startswith("0") else txt


def main():
    parser = argparse.ArgumentParser(description="Correct plan using augmented toolset to compute the answer.")
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    answer_value = compute_total()
    answer_str = format_as_10k_style(answer_value)

    with open(args.output, "w") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()