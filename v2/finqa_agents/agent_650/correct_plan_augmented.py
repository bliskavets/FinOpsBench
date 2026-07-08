import argparse

from tools_augmented import (
    PRIMARY_TICKER,
    find_company_id_by_ticker,
    list_dividend_events_for_year,
    quarter_from_date,
    compute_percentage_truncate,
)


def main() -> None:
    """Entry-point for computing the final answer inside the augmented env."""

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to file where the answer must be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Resolve the internal company identifier from the public ticker.
    # ------------------------------------------------------------------
    company_id = find_company_id_by_ticker(PRIMARY_TICKER)

    # ------------------------------------------------------------------
    # 2) Pull *all* dividend events for the target fiscal year.
    # ------------------------------------------------------------------
    events_2014 = list_dividend_events_for_year(company_id=company_id, year=2014)

    # ------------------------------------------------------------------
    # 3) Map each event to its calendar quarter and isolate Q1 & Q4 amounts.
    # ------------------------------------------------------------------
    q1_amount = None
    q4_amount = None

    for evt in events_2014:
        qtr = quarter_from_date(evt["declaration_date"])
        if qtr == 1:
            q1_amount = evt["amount"]
        elif qtr == 4:
            q4_amount = evt["amount"]

    if q1_amount is None or q4_amount is None:
        raise RuntimeError("Failed to find both Q1 and Q4 dividend amounts for 2014.")

    # ------------------------------------------------------------------
    # 4) Compute the requested percentage value (truncate decimals).
    # ------------------------------------------------------------------
    answer = compute_percentage_truncate(numerator=q4_amount, denominator=q1_amount)

    # ------------------------------------------------------------------
    # 5) Persist the answer for the evaluation harness to consume.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
