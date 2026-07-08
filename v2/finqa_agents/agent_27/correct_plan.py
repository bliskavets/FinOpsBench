import argparse

from tools import (
    get_operating_profit_margin_adjusted,
    compute_difference,
    format_as_percentage,
)


def main():
    """Compute the difference in operating profit margins (as adjusted)
    between 2015 and 2016 using the high-level tools that wrap the underlying
    database.  The result is written to the file provided via --output and is
    also returned as a string so that other modules could import & reuse the
    function if desired.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # 1️⃣  Retrieve the individual margins via the abstraction tools
    margin_2016 = get_operating_profit_margin_adjusted(2016)
    margin_2015 = get_operating_profit_margin_adjusted(2015)

    # 2️⃣  Compute the year-over-year difference
    diff_value = compute_difference(later_value=margin_2016, earlier_value=margin_2015)

    # 3️⃣  Format as a human-readable percentage string (e.g. "1.6%")
    answer = format_as_percentage(diff_value)

    # 4️⃣  Persist the answer so the evaluation harness can read it back
    with open(args.output, "w") as f:
        f.write(answer)

    return answer


if __name__ == "__main__":
    main()
