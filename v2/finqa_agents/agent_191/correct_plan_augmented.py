import argparse

from tools_augmented import (
    get_company_id,
    get_ratio_id,
    get_ratio_value,
    compute_percent_change,
    format_percentage,
)


def main():
    """Derive the percent change in Entergy's debt-to-capital ratio from
    2012 to 2013 by chaining several domain-level tools provided in
    tools_augmented.py.  The function performs a multi-hop retrieval:

    1. Map the human-readable company name to its primary-key ID.
    2. Map the ratio short name to its primary-key ID.
    3. Fetch the concrete ratio numbers for the two target years.
    4. Compute the absolute percentage change.
    5. Format the numeric result as a percentage string with two decimals.
    """

    parser = argparse.ArgumentParser(
        description="Compute percent change in Entergy's debt-to-capital ratio (2012→2013)."
    )
    parser.add_argument("--output", required=True, help="Path of the file that will receive the answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Resolve foreign-key IDs from human-readable labels.
    # ------------------------------------------------------------------
    company_name = "Entergy"
    ratio_name = "debt_to_capital"

    company_id = get_company_id(company_name)
    ratio_id = get_ratio_id(ratio_name)

    if company_id is None:
        raise RuntimeError(f"Company '{company_name}' not found in DB.")
    if ratio_id is None:
        raise RuntimeError(f"Ratio '{ratio_name}' not found in DB.")

    # ------------------------------------------------------------------
    # Step-2: Pull the ratio values for 2013 and 2012.
    # ------------------------------------------------------------------
    value_2013 = get_ratio_value(ratio_id, company_id, 2013)
    value_2012 = get_ratio_value(ratio_id, company_id, 2012)

    if value_2013 is None or value_2012 is None:
        raise RuntimeError("Necessary ratio values are missing from the database.")

    # ------------------------------------------------------------------
    # Step-3: Calculate the absolute percent change.
    # ------------------------------------------------------------------
    pct_change = compute_percent_change(value_2013, value_2012, absolute=True)

    # ------------------------------------------------------------------
    # Step-4: Neatly format the answer for human consumption.
    # ------------------------------------------------------------------
    answer = format_percentage(pct_change, precision=2)

    # ------------------------------------------------------------------
    # Step-5: Persist the answer so that the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)

    # Return value is handy when debugging interactively.
    return answer


if __name__ == "__main__":
    main()
