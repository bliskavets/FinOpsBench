import argparse

from tools_augmented import (
    list_target_companies,
    get_acquisition_codes_by_target,
    get_item_fair_value,
    calculate_percentage,
)


def robust_find_acquisition_code(keyword: str) -> str:
    """Locate the acquisition code that matches the *keyword* in the target-company name.

    The function first tries the two-step path (company → codes). If that yields
    nothing—e.g., because the company list is empty for whatever reason—it falls
    back to querying acquisition codes directly with the keyword.  The first
    code in alphabetical order is returned to keep the result deterministic.
    """
    # Preferred path: discover the full company name first -------------------
    for company in list_target_companies():
        if keyword.lower() in company.lower():
            codes = get_acquisition_codes_by_target(company)
            if codes:
                return sorted(codes)[0]

    # Fallback path: ask for codes using the raw keyword ---------------------
    codes = get_acquisition_codes_by_target(keyword)
    if codes:
        return sorted(codes)[0]

    raise ValueError(f"Could not locate an acquisition code for keyword '{keyword}'.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the acquisition code for the ICOS transaction
    # ------------------------------------------------------------------
    acq_code = robust_find_acquisition_code("ICOS")  # expected → "LLY-ICOS"

    # ------------------------------------------------------------------
    # 2. Fetch the valuation figures we need
    # ------------------------------------------------------------------
    numerator = get_item_fair_value(acq_code, "tax benefit of net operating losses")
    denominator = get_item_fair_value(acq_code, "total purchase price")

    if numerator is None or denominator is None:
        raise ValueError("Necessary valuation figures are missing from the database.")

    # ------------------------------------------------------------------
    # 3. Calculate and persist the percentage (one decimal place)
    # ------------------------------------------------------------------
    answer = calculate_percentage(numerator, denominator, decimals=1)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()