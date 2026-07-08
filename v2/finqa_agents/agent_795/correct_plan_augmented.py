import argparse

from tools_augmented import (
    get_year_end_outstanding_shares,
    compute_difference,
    calculate_percentage,
    truncate_to_integer,
)


def main():
    """Derive the percentage increase in outstanding shares from 2011 → 2012
    by chaining multiple helper tools provided in the *augmented* toolkit.
    """
    parser = argparse.ArgumentParser(
        description="Compute 2012 percentage increase in shares outstanding using augmented tools.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file that will contain the computed answer",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Retrieve the raw data points via database abstraction tools
    # ------------------------------------------------------------------
    shares_2011 = get_year_end_outstanding_shares(2011)
    shares_2012 = get_year_end_outstanding_shares(2012)

    # ------------------------------------------------------------------
    # 2️⃣  Calculate the absolute change (ΔShares)
    # ------------------------------------------------------------------
    delta_shares = compute_difference(shares_2011, shares_2012)

    # ------------------------------------------------------------------
    # 3️⃣  Convert the absolute change into a percentage of the 2011 base
    # ------------------------------------------------------------------
    pct_change = calculate_percentage(delta_shares, shares_2011)

    # ------------------------------------------------------------------
    # 4️⃣  Mirror the reporting convention ⇒ integer portion followed by ".%"
    # ------------------------------------------------------------------
    pct_integer = truncate_to_integer(pct_change)
    final_answer = f"{pct_integer}.%"  # e.g. "33.%"

    # ------------------------------------------------------------------
    # 5️⃣  Persist the answer for automated evaluation
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(final_answer)


if __name__ == "__main__":
    main()
