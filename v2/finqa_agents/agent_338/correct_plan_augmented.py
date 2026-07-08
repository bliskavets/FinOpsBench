import argparse

from tools_augmented import (
    get_company_ticker,
    get_fiscal_year_end_date,
    get_total_return_series_id,
    get_series_value_on,
    compute_percentage_return,
)


# ---------------------------------------------------------------------------
# Deterministic (non-agentic) implementation of the multi-hop plan that a
# competent tool-using agent would have to discover.  This script will be
# executed during evaluation to obtain the authoritative answer.
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute Global Payments' rate of return between FY-end 2002 and 2003 using augmented tools."  # noqa
    )
    parser.add_argument("--output", required=True, help="Where to write the answer string.")
    args = parser.parse_args()

    # Hop-1: Resolve human-readable company name to ticker symbol.
    company_name = "Global Payments Inc."
    ticker = get_company_ticker(company_name)

    # Hop-2: Translate ticker to a unique total-return series identifier.
    series_id = get_total_return_series_id(ticker)

    # Hop-3: Determine the two fiscal year-end dates relevant to the question.
    start_date = get_fiscal_year_end_date(2002)
    end_date = get_fiscal_year_end_date(2003)

    # Hop-4: Fetch the indexed total-return values for those dates.
    start_value = get_series_value_on(series_id, start_date)
    end_value = get_series_value_on(series_id, end_date)

    # Hop-5: Compute percentage return.
    answer = compute_percentage_return(start_value, end_value)

    # Persist result so that the evaluation harness can read it.
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()