import argparse
from tools_augmented import (
    list_companies,
    list_share_classes,
    list_quarter_descriptions,
    get_quarter_price_high,
    get_quarter_price_low,
    compute_percentage_change,
)

def pick_registrant_company() -> str:
    """Return the company name that corresponds to the narrative's registrant.
    We locate the first company whose name contains the word "registrant"
    (case-insensitive).  The augmented DB generator inserts exactly one such
    company – "Registrant Corp." – therefore this heuristic is deterministic
    while still exercising the discovery tools.
    """
    for cname in list_companies():
        if "registrant" in cname.lower():
            return cname
    raise RuntimeError("Could not find the Registrant company in DB.")


def pick_share_class_a(company_name: str) -> str:
    """Return the symbol of the Class A share class for *company_name*."""
    for symbol in list_share_classes(company_name):
        if symbol.upper() == "A":
            return symbol
    raise RuntimeError(f"Class A not available for company '{company_name}'.")


def pick_june_30_quarter(company_name: str, year: int) -> str:
    """Return the textual description of the quarter that ends on June 30."""
    for desc in list_quarter_descriptions(company_name, year):
        if "june 30" in desc.lower():
            return desc
    raise RuntimeError("June 30 quarter not found for the given year.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute % change from low to high for Registrant Corp.'s Class A shares (Q2 2004)."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    # Step 1 – Discover the correct company name.
    company = pick_registrant_company()

    # Step 2 – Identify the proper share class (A).
    share_class = pick_share_class_a(company)

    # Step 3 – Locate the relevant quarter description for 2004.
    quarter_desc = pick_june_30_quarter(company, 2004)

    # Step 4 – Fetch high & low prices via dedicated tools.
    high_price = get_quarter_price_high(company, share_class, 2004, quarter_desc)
    low_price = get_quarter_price_low(company, share_class, 2004, quarter_desc)

    # Step 5 – Compute the percentage change from low → high.
    pct_change = compute_percentage_change(low_price, high_price, decimal_places=1)

    answer = f"{pct_change}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
