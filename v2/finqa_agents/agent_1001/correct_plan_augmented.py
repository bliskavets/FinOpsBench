import argparse

from tools_augmented import (
    get_opening_balance,
    get_options_granted,
    get_options_exercised,
    get_options_forfeited,
    compute_net_activity,
    compute_year_end_balance,
    percentage_change,
)


def derive_year_end_balance(year: int) -> int:
    """Derive the outstanding-options balance at 31-Dec *year*.

    The figure is reconstructed from:
      • opening balance on 1-Jan of *year*
      • net activity (granted – exercised – forfeited) during *year*
    """
    opening = get_opening_balance(year)
    granted = get_options_granted(year)
    exercised = get_options_exercised(year)
    forfeited = get_options_forfeited(year)

    net = compute_net_activity(granted, exercised, forfeited)
    return compute_year_end_balance(opening, net)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in outstanding stock options between 2005 and 2008 using the augmented toolset.",
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – reconstruct 31-Dec balances for 2005 and 2008 separately
    # ------------------------------------------------------------------
    closing_2005 = derive_year_end_balance(2005)
    closing_2008 = derive_year_end_balance(2008)

    # ------------------------------------------------------------------
    # Step 2 – compute the percentage change over the period
    # ------------------------------------------------------------------
    answer = percentage_change(closing_2005, closing_2008, precision=1)

    # ------------------------------------------------------------------
    # Step 3 – persist answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
