import argparse
from tools_augmented import (
    list_available_years,
    get_net_cash_from_operations,
    get_calculated_cash_flow,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of 2013 net cash from operations that is retained as cash flow using the *augmented* toolset."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the answer string will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-0  (Sanity / exploration) – obtain the list of years so the
    #         logic remains data-driven and does not hard-code 2013.
    # ------------------------------------------------------------------
    available_years = list_available_years()
    if 2013 not in available_years:
        raise RuntimeError(
            "The augmented database does not contain the year 2013; cannot proceed."
        )

    # ------------------------------------------------------------------
    # Step-1  Retrieve the primary GAAP figure (denominator of the ratio)
    # ------------------------------------------------------------------
    net_ops_2013 = get_net_cash_from_operations(2013)
    if net_ops_2013 is None:
        raise ValueError("Missing \"net cash from operations\" for 2013.")

    # ------------------------------------------------------------------
    # Step-2  Compute the bespoke cash-flow metric for 2013 through the
    #         higher-level helper that internally chains lower-level
    #         retrieval and arithmetic tools.
    # ------------------------------------------------------------------
    cash_flow_2013 = get_calculated_cash_flow(2013)
    if cash_flow_2013 is None:
        raise ValueError("Could not derive the 2013 cash-flow metric.")

    # ------------------------------------------------------------------
    # Step-3  Translate the two values into the requested percentage.
    # ------------------------------------------------------------------
    percent_retained = calculate_percentage(cash_flow_2013, net_ops_2013, precision=2)

    # ------------------------------------------------------------------
    # Step-4  Persist the final answer so the evaluation harness can
    #         compare it with the model’s output.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(percent_retained)


if __name__ == "__main__":
    main()
