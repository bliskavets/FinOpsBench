import argparse

from tools import (
    get_hqla_excess_net_outflows_value,
    calculate_percentage_change,
    format_as_percentage_string,
)


def main():
    """Derive the required answer strictly via tool usage.

    Steps:
        1. Fetch 2016 and 2017 HQLa-excess-of-net-outflows figures using the
           dedicated database access tool.
        2. Compute the percentage increase between the two years with the
           numeric helper tool.
        3. Turn the numeric result into the presentation format demanded by
           the question (e.g., "15.1%") with the formatting tool.
        4. Persist the answer into the file path supplied through
           --output so that the evaluation harness can pick it up.
    """
    parser = argparse.ArgumentParser(
        description="Compute percentage increase of HQLa in excess of net outflows from 2016 to 2017 via tool chain.")
    parser.add_argument("--output", required=True, help="Destination file for the computed answer")
    args = parser.parse_args()

    # 1. Data retrieval ------------------------------------------------------
    value_2017 = get_hqla_excess_net_outflows_value(2017)
    value_2016 = get_hqla_excess_net_outflows_value(2016)

    # 2. Calculation ---------------------------------------------------------
    pct_increase = calculate_percentage_change(value_2017, value_2016, decimals=1)

    # 3. Formatting ----------------------------------------------------------
    answer_str = format_as_percentage_string(pct_increase, decimals=1)

    # 4. Output --------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer_str)

    # Also return in case the caller imports and invokes main() directly
    return answer_str


if __name__ == "__main__":
    main()
