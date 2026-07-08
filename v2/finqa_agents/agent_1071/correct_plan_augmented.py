import argparse

# Import the richer tool-set that operates on the *augmented* database
from tools_augmented import (
    get_total_long_term_debt,
    get_current_maturities_long_term_debt,
    get_metric_amount,  # generic fallback
)

###############################################################################
# Core financial logic                                                        #
###############################################################################

def compute_aggregate_long_term_debt_inclusive_of_current_maturities() -> float:
    """Return the aggregate long-term debt (incl. current maturities) for
    KMP fiscal-year 2013.

    The calculation is straightforward once the *correct* metric categories
    are identified:

        aggregate = TOTAL_LONG_TERM_DEBT  +  CURRENT_MATURITIES_LTD

    Both figures are expressed in *millions of U.S. dollars*.  The final
    result is rounded to one decimal place to mirror typical 10-K precision.
    """
    company = "KMP"
    fiscal_year = 2013

    # 1) Attempt to fetch the required metrics via their dedicated helpers
    total_ltd = get_total_long_term_debt(company, fiscal_year)
    current_maturities = get_current_maturities_long_term_debt(company, fiscal_year)

    # 2) Defensive fallback – if, for any reason, a dedicated helper returns
    #    None we re-query through the generic `get_metric_amount` interface.
    if total_ltd is None:
        total_ltd = get_metric_amount(company, "TOTAL_LONG_TERM_DEBT", fiscal_year)
    if current_maturities is None:
        current_maturities = get_metric_amount(company, "CURRENT_MATURITIES_LTD", fiscal_year)

    if total_ltd is None or current_maturities is None:
        raise RuntimeError("Required financial metrics not found in the database")

    aggregate = total_ltd + current_maturities
    return round(aggregate, 1)

###############################################################################
# CLI wrapper                                                                 #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Compute KMP's 2013 aggregate long-term debt inclusive of current "
            "maturities using the augmented synthetic database."
        )
    )
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    answer_value = compute_aggregate_long_term_debt_inclusive_of_current_maturities()

    # Persist the answer so the evaluation harness can read it
    with open(args.output, "w") as fp:
        fp.write(str(answer_value))


if __name__ == "__main__":
    main()
