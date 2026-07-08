import argparse
from typing import List

from tools_augmented import (
    resolve_item_name_to_id,
    list_years_with_data_for_item,
    fetch_amount_for_item_year,
    compute_average,
)


def get_short_term_borrowings_for_years(target_years: List[int]) -> List[float]:
    """Helper that collects short-term borrowings amounts for the requested years.

    The function purposefully performs multiple tool invocations to demonstrate
    a possible multi-hop path: name → id → available years → yearly look-ups.
    """
    # 1) Translate the human-readable item name to the internal id.
    item_id = resolve_item_name_to_id("Short-term borrowings")

    # 2) Discover which years actually have data (defensive programming).
    available_years = set(list_years_with_data_for_item(item_id))

    # 3) Fetch the amounts only for the intersection of requested ↔ available.
    amounts: List[float] = []
    for yr in target_years:
        if yr not in available_years:
            raise ValueError(f"No short-term borrowing data for year {yr} in DB.")
        amt = fetch_amount_for_item_year(item_id, yr)
        amounts.append(amt)
    return amounts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ---------------- Plan Execution ----------------
    # Step A: Retrieve the numeric values for 2013 and 2014.
    amounts_2013_2014 = get_short_term_borrowings_for_years([2013, 2014])

    # Step B: Compute their arithmetic mean using the dedicated helper.
    average_value = compute_average(amounts_2013_2014)  # rounded to 2 decimals internally

    # Step C: Persist the answer in a format suitable for exact string comparison.
    answer_str = f"{average_value:.2f}"
    with open(args.output, "w") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
