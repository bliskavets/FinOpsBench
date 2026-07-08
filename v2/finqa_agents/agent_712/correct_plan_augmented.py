import argparse
from tools_augmented import (
    get_company_id_by_ticker,
    find_quarter_ids_for_company,
    get_price_value,
)


def compute_max_variance_for_ce_sep_2005() -> float:
    """Derive the required variance via the augmented tool chain.

    Step-by-step reasoning (each step corresponds to at least one tool call):

    1. Resolve the internal *company_id* for Celanese by its NYSE ticker
       ("CE") using `get_company_id_by_ticker`.
    2. Obtain all **quarter IDs** for that company whose textual label
       contains the substring "September" and the year 2005 via
       `find_quarter_ids_for_company`.
    3. For every candidate quarter, retrieve the **separate** price rows
       for "high" and "low" using `get_price_value`.
    4. Compute the variance (high − low) for each candidate and keep the
       maximum value.
    5. Round to two decimals as per the expected answer formatting.
    """

    # Step-1: company lookup
    company_id = get_company_id_by_ticker("CE")
    if company_id is None:
        raise RuntimeError("Ticker 'CE' not found in database – cannot proceed.")

    # Step-2: identify the relevant quarter(s)
    quarter_ids = find_quarter_ids_for_company(
        company_id,
        month_keyword="September",
        year=2005,
    )
    if not quarter_ids:
        raise RuntimeError("No CE quarter found for September 2005.")

    # Step-3 & 4: gather prices and compute variances
    max_variance = None
    for qid in quarter_ids:
        high_price = get_price_value(qid, "high")
        low_price = get_price_value(qid, "low")
        # Defensive: ensure both prices exist
        if high_price is None or low_price is None:
            continue
        variance = high_price - low_price
        if (max_variance is None) or (variance > max_variance):
            max_variance = variance

    if max_variance is None:
        raise RuntimeError("Could not compute variance – missing price data.")

    return round(max_variance, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer string to.")
    args = parser.parse_args()

    answer = compute_max_variance_for_ce_sep_2005()

    # Persist the answer as plain text
    with open(args.output, "w") as f_out:
        f_out.write(str(answer))


if __name__ == "__main__":
    main()
