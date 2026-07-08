import argparse

from tools_augmented import (
    get_net_investing_cash_flow,
    absolute_value,
    calculate_percentage_change,
    format_as_percentage,
)


def main():
    """Compute the percentage change in *absolute* net investing cash-flows
    (used) from 2009 → 2010 using the augmented toolset.
    """
    parser = argparse.ArgumentParser(
        description="Compute the required percentage change via augmented tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the final answer will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1: Retrieve NET investing cash-flows for 2010 and 2009.  Values
    #         are returned in *billions* of USD and retain their sign (− =
    #         cash *used*).
    # ------------------------------------------------------------------
    net_2010 = get_net_investing_cash_flow(2010)  # expected ≈ −4.2
    net_2009 = get_net_investing_cash_flow(2009)  # expected ≈ −3.2

    # ------------------------------------------------------------------
    # STEP 2: Work with ABSOLUTE magnitudes because the question concerns the
    #         *amount* of cash used (regardless of direction sign).
    # ------------------------------------------------------------------
    abs_2010 = absolute_value(net_2010)  # 4.2
    abs_2009 = absolute_value(net_2009)  # 3.2

    # ------------------------------------------------------------------
    # STEP 3: Compute the percentage change from 2009 → 2010.
    #         Formula: (new − old) / old × 100
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(abs_2010, abs_2009)

    # ------------------------------------------------------------------
    # STEP 4: Format the numeric result with two decimal places and a "%".
    # ------------------------------------------------------------------
    answer = format_as_percentage(pct_change, decimals=2)

    # ------------------------------------------------------------------
    # STEP 5: Persist the answer so the evaluation harness can verify it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()