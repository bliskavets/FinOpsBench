import argparse
from typing import List

from tools import list_available_reserve_years, get_unfunded_commitment_reserve


def compute_total_unfunded_commitment(years: List[int]) -> int:
    """Return the sum of unfunded-commitment reserves for the supplied fiscal years.

    Parameters
    ----------
    years : List[int]
        A list of fiscal years (e.g., [2008, 2007]).

    Returns
    -------
    int
        Total reserve amount in millions.
    """
    total = 0
    for yr in years:
        reserve = get_unfunded_commitment_reserve(yr)
        total += reserve
    return total


def main():
    parser = argparse.ArgumentParser(
        description="Compute the total amount of unfunded-commitment reserves for 2008 and 2007."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the final answer will be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover which fiscal years have reserve data available.
    # ------------------------------------------------------------------
    available_years = list_available_reserve_years()

    # ------------------------------------------------------------------
    # 2. From the specification we need only 2008 and 2007.
    #    Validate they exist in the DB to avoid silent failures.
    # ------------------------------------------------------------------
    target_years = [2008, 2007]
    missing = [yr for yr in target_years if yr not in available_years]
    if missing:
        raise ValueError(f"Required reserve data missing for years: {missing}")

    # ------------------------------------------------------------------
    # 3. Retrieve the reserves and aggregate them.
    # ------------------------------------------------------------------
    total_reserve = compute_total_unfunded_commitment(target_years)

    # ------------------------------------------------------------------
    # 4. Persist the answer as plain text.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(total_reserve))


if __name__ == "__main__":
    main()
