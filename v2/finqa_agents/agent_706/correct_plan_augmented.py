import argparse

from tools_augmented import (
    list_all_obligation_names,
    find_obligation_id_by_name,
    find_timeframe_id_by_label,
    list_supported_currency_codes,
    get_amount_mn_for_obligation_timeframe,
    convert_to_usd,
)


def compute_current_portion_percentage() -> str:
    """Return the percentage of long-term debt that is classified as a
    *current* liability (i.e. maturing within the next fiscal year).

    Steps executed with the augmented tool-set (more than one hop):
        1. Inspect the available obligation names (noise awareness).
        2. Resolve the numeric id for "long-term debt".
        3. Resolve timeframe ids for both the *total* bucket and the
           *2013-2014* bucket (the latter corresponds to amounts due during
           2013, hence current on the 12-31-2012 balance sheet).
        4. Fetch the TOTAL amount in USD directly.
        5. Fetch the *current* amount in EUR (adds an extra indirection) and
           convert it into USD using the provided FX-conversion helper.
        6. Compute the percentage, round to one decimal, append "%" and return.
    """
    # 1 ─ Scan all obligation names (not strictly required, demonstrates multi-hop)
    _ = list_all_obligation_names()

    # 2 ─ Obtain the primary key for the obligation we care about
    ltd_obligation_id = find_obligation_id_by_name("long-term debt")

    # 3 ─ Resolve timeframe ids
    tf_total_id = find_timeframe_id_by_label("total")
    tf_current_id = find_timeframe_id_by_label("2013-2014")

    # 4 ─ Total amount in USD
    total_debt_usd = get_amount_mn_for_obligation_timeframe(
        ltd_obligation_id, tf_total_id, "USD"
    )

    # 5 ─ Amount due next year fetched in EUR then converted to USD
    # Pick EUR only if the DB supports it – otherwise fall back to USD.
    if "EUR" in list_supported_currency_codes():
        current_amt_eur = get_amount_mn_for_obligation_timeframe(
            ltd_obligation_id, tf_current_id, "EUR"
        )
        current_amt_usd = convert_to_usd(current_amt_eur, "EUR")
    else:
        current_amt_usd = get_amount_mn_for_obligation_timeframe(
            ltd_obligation_id, tf_current_id, "USD"
        )

    if total_debt_usd == 0:
        raise ValueError("Total debt is zero – cannot compute percentage.")

    pct = round(current_amt_usd / total_debt_usd * 100, 1)
    return f"{pct}%"


def main(output_path: str):
    answer = compute_current_portion_percentage()
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    main(args.output)
