import argparse
from typing import List

# Import augmented tools
from tools_augmented import (
    search_obligation_types,
    list_years_with_balance,
    get_december31_balance,
    average,
)


def identify_obligation_code() -> str:
    """Identify the obligation *code* that corresponds to commercial mortgage
    recourse obligations.

    We do not hard-code the code (which we know is "CMRO"), but instead perform
    a keyword search so that the logic mirrors what a reasoning agent would do.
    """
    # Search by keyword "commercial mortgage" (case-insensitive)
    matches = search_obligation_types("commercial mortgage")
    if not matches:
        raise RuntimeError(
            "No obligation types found matching keyword 'commercial mortgage'."
        )

    # Among potential matches pick the one whose display name explicitly
    # contains the phrase "Commercial Mortgage Recourse Obligations".
    for m in matches:
        if "commercial mortgage recourse obligations" in m["display_name"].lower():
            return m["code"]

    # Fallback – just pick the first match (should not normally happen)
    return matches[0]["code"]


def fetch_balances(code: str, target_years: List[int]) -> List[float]:
    """Retrieve the December-31 balances (in millions) for *code* across the
    specified *target_years*.
    """
    balances = []

    available_years = list_years_with_balance(code)
    missing = [y for y in target_years if y not in available_years]
    if missing:
        raise RuntimeError(
            f"Required balance year(s) {missing} not available for obligation {code}."
        )

    for yr in target_years:
        bal = get_december31_balance(code, yr)
        balances.append(bal)
    return balances


def compute_required_average(balances: List[float]) -> int:
    """Compute the arithmetic mean of *balances* and round it to the nearest
    whole number, returning it as an int (per expected answer format)."""
    avg_val = average(balances)
    return int(round(avg_val))


def main():
    parser = argparse.ArgumentParser(
        description="Correct augmented plan: average Dec-31 CMRO balances for 2014 & 2013."
    )
    parser.add_argument("--output", required=True, help="Output file to write the answer.")
    args = parser.parse_args()

    # Step 1 – identify the relevant obligation code via keyword search
    code = identify_obligation_code()

    # Step 2 – obtain the two December-31 balances
    target_years = [2014, 2013]
    balances = fetch_balances(code, target_years)

    # Step 3 – compute the average and format the final answer
    answer_int = compute_required_average(balances)
    answer_str = str(answer_int)

    # Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()