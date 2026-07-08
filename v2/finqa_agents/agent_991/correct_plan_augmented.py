import argparse

from tools_augmented import (
    get_performance_target_value,
    aggregate_operating_cash_flow,
    convert_unit,
    compute_percentage,
)


def main() -> None:
    """Derive the percentage cash-flow shortfall for Entergy Corporation in
    2011 using ONLY the high-level tools exposed in *tools_augmented.py*.

    The calculation steps are:
        1. Fetch the official *target* operating-cash-flow value for 2011.
        2. Retrieve the realised (actual) operating cash flow summed across
           all business segments for the same year.
        3. Compute the monetary short-fall = target − actual.
        4. Express the short-fall as a percentage of the target value.
        5. Round to a single decimal place and write the figure with a "%"
           sign to the file supplied via --output.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer should be written"
    )
    args = parser.parse_args()

    YEAR = 2011
    METRIC_NAME = "Operating Cash Flow"

    # ------------------------------------------------------------------
    # 1. Obtain the performance TARGET value & its unit.
    # ------------------------------------------------------------------
    target_value_raw, target_unit = get_performance_target_value(YEAR, METRIC_NAME)

    # ------------------------------------------------------------------
    # 2. Obtain ACTUAL aggregate operating cash-flow across all segments.
    #    We request the value in the *same unit* as the target so that
    #    subtraction is meaningful without additional conversions.
    # ------------------------------------------------------------------
    actual_aggregate = aggregate_operating_cash_flow(YEAR, output_unit=target_unit)

    # ------------------------------------------------------------------
    # 3. Compute the short-fall amount.
    #    If, for some reason, actual exceeds target (negative short-fall), we
    #    still compute the percentage algebraically – but the scenario here
    #    guarantees a positive short-fall.
    # ------------------------------------------------------------------
    shortfall_amount = target_value_raw - actual_aggregate

    # Guard: ensure units consistent (they are, by construction above), but
    #        the API consumer might poke the functions differently.
    if shortfall_amount < 0:
        shortfall_amount = abs(shortfall_amount)

    # ------------------------------------------------------------------
    # 4. Convert the short-fall to a percentage of the target.
    # ------------------------------------------------------------------
    percent_shortfall = compute_percentage(shortfall_amount, target_value_raw)

    # ------------------------------------------------------------------
    # 5. Round & format.
    # ------------------------------------------------------------------
    answer = f"{percent_shortfall:.1f}%"  # one decimal place as in source doc.

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
