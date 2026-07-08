import argparse

from tools_augmented import (
    get_quarterly_obligation,
    compute_percentage_increase,
    format_percentage,
)


def main() -> None:
    """Derive the percentage growth in asset-retirement obligations from
    2008-Q4 to 2009-Q4 using the higher-level tool abstractions that sit on
    top of the augmented synthetic database.
    """
    parser = argparse.ArgumentParser(
        description="Compute % increase in ARO via augmented tool stack"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path where the final answer will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Retrieve the Q4 obligation balances for the two target years
    # ------------------------------------------------------------------
    aro_2008_q4 = get_quarterly_obligation(2008, "Q4")
    aro_2009_q4 = get_quarterly_obligation(2009, "Q4")

    # ------------------------------------------------------------------
    # 2) Calculate the percentage increase year-over-year
    # ------------------------------------------------------------------
    pct_growth = compute_percentage_increase(aro_2009_q4, aro_2008_q4)

    # ------------------------------------------------------------------
    # 3) Format the result for presentation
    # ------------------------------------------------------------------
    answer = format_percentage(pct_growth, decimals=1)

    # Persist to disk (evaluation harness expects a plain string)
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
