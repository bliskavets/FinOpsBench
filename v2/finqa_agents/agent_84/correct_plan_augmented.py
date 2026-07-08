import argparse

from tools_augmented import get_company_sales_local, convert_to_usd


def percentage_bigger(bigger: float, smaller: float) -> str:
    """Return how much bigger `bigger` is than `smaller` as percentage string."""
    pct = (bigger / smaller - 1) * 100
    if pct.is_integer():
        pct = int(pct)
    return f"{pct}%"


def usd_sales(company: str, year: int) -> float:
    """Helper that performs the two-hop retrieval → conversion workflow."""
    # Hop-1: obtain the sales figure as reported in the local currency
    local_info = get_company_sales_local(company, year)

    # Hop-2: convert that amount into USD for the requested year
    return convert_to_usd(local_info["amount"], local_info["currency"], year)


def main():
    parser = argparse.ArgumentParser(description="Compute how much bigger Firth Rixson 2014 sales are versus Tital (augmented plan).")
    parser.add_argument("--output", required=True, help="Path to store the answer")
    args = parser.parse_args()

    # Retrieve USD-denominated sales via the two-step workflow defined above
    firth_rixson_2014 = usd_sales("Firth Rixson", 2014)
    tital_2014 = usd_sales("Tital", 2014)

    # Calculate the required percentage difference
    answer = percentage_bigger(firth_rixson_2014, tital_2014)

    # Persist the answer so that the evaluation harness can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()