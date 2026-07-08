import argparse
from tools_augmented import (
    get_interest_gross,
    get_penalties_gross,
    add_two_numbers,
    get_net_utb_effective_tax_rate,
    calculate_percentage_truncate,
)


def main():
    """Follow a multi-step deterministic path through the augmented tool set
    to obtain the requested percentage figure (19.4%).
    1. Fetch the *interest* portion of accrued interest & penalties at
       2007-01-01.
    2. Fetch the *penalties* portion at the same date.
    3. Add those two components together – this yields the total gross
       interest & penalties (65).
    4. Retrieve the denominator: net UTB affecting the effective tax rate at
       2007-12-31 (334).
    5. Compute the percentage using truncation to one decimal place.
    """

    parser = argparse.ArgumentParser(description="Compute the percentage of interest & penalties within gross UTB – augmented plan")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    # Step 1 – individual components
    interest = get_interest_gross("2007-01-01")
    penalties = get_penalties_gross("2007-01-01")

    # Step 2 – combine components
    total_interest_penalties = add_two_numbers(interest, penalties)

    # Step 3 – denominator
    net_utb_dec31 = get_net_utb_effective_tax_rate("2007-12-31")

    # Step 4 – percentage (truncate to one decimal place)
    percent = calculate_percentage_truncate(total_interest_penalties, net_utb_dec31, decimals=1)

    # Persist result
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(percent)


if __name__ == "__main__":
    main()
