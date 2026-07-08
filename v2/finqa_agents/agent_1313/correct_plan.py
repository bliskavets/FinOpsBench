import argparse
from tools import list_companies, get_cumulative_return, compute_absolute_difference


def find_company(partial_name: str, companies):
    """Utility to locate the full company name containing a partial string (case-insensitive)."""
    for comp in companies:
        if partial_name.lower() in comp.lower():
            return comp
    raise ValueError(f"Company containing '{partial_name}' was not found in the database.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer must be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover what companies are present (demonstrates multi-hop use)
    # ------------------------------------------------------------------
    companies = list_companies()

    # 2. Resolve the exact stored names for the two entities of interest
    e_trade_name = find_company("e*trade financial corporation", companies)
    sp_super_name = find_company("s&p super cap diversified financials", companies)

    # 3. Fetch the cumulative total returns for both entities at 12/07
    date_code = "12/07"
    e_trade_return = get_cumulative_return(e_trade_name, date_code)
    sp_super_return = get_cumulative_return(sp_super_name, date_code)

    # 4. Compute the absolute difference and format the final answer
    diff = compute_absolute_difference(e_trade_return, sp_super_return, decimals=2)
    answer = f"{diff}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
