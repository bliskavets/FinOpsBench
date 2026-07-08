import argparse

# Import the high-level tools that abstract away direct DB access
from tools import (
    get_total_long_term_debt_2013_kmp,
    get_current_maturities_of_long_term_debt_2013,
)


def compute_aggregate_debt() -> float:
    """Compute the aggregate long-term debt inclusive of current maturities.

    The financial definition of the requested metric is simply the sum of:
      • Total long-term debt 2013 KMP
      • Current maturities of long-term debt 2013

    Both components are returned (in millions) by the helper tools imported
    above.  The result is rounded to a single decimal place, mirroring the
    precision shown in the underlying financial statement.
    """
    total_long_term = get_total_long_term_debt_2013_kmp()
    current_maturities = get_current_maturities_of_long_term_debt_2013()
    aggregate = total_long_term + current_maturities
    return round(aggregate, 1)


def main():
    parser = argparse.ArgumentParser(
        description="Calculate aggregate 2013 KMP long-term debt inclusive of current maturities"
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer_value = compute_aggregate_debt()

    # Write the numeric answer as a plain string so the evaluator can parse it
    with open(args.output, "w") as f_out:
        f_out.write(str(answer_value))


if __name__ == "__main__":
    main()