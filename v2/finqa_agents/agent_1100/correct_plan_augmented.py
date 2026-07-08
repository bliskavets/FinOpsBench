import argparse
from tools_augmented import (
    get_company_id_by_ticker,
    get_share_classes,
    list_quarters_for_year,
    get_quarterly_high_price,
    calculate_growth_rate,
)


def _pick_class_id(company_id: int, class_name_keyword: str = "class a") -> int:
    """Return *class_id* whose *class_name* contains the given keyword."""
    for sc in get_share_classes(company_id):
        if class_name_keyword.lower() in sc["class_name"].lower():
            return sc["class_id"]
    raise ValueError(f"No share class matching '{class_name_keyword}' for company {company_id}.")


def _find_september_quarter(company_id: int, class_id: int, year: int) -> str:
    """Locate the exact quarter label that mentions the month 'september'."""
    for q in list_quarters_for_year(company_id, class_id, year):
        if "september" in q.lower():
            return q
    raise ValueError(f"September quarter not found for year {year}.")


def main(output_path: str):
    # 1. Identify company by ticker (the scenario refers to its common stock)
    company_id = get_company_id_by_ticker("XYZ")

    # 2. Choose the relevant share class (Class A)
    class_id = _pick_class_id(company_id, "class a")

    # 3. Determine the quarter labels for 2005 and 2006 that correspond to September
    q_2005 = _find_september_quarter(company_id, class_id, 2005)
    q_2006 = _find_september_quarter(company_id, class_id, 2006)

    # 4. Fetch their high prices
    high_2005 = get_quarterly_high_price(company_id, class_id, 2005, q_2005)
    high_2006 = get_quarterly_high_price(company_id, class_id, 2006, q_2006)

    # 5. Compute growth rate
    growth = calculate_growth_rate(initial_price=high_2005, final_price=high_2006)

    # 6. Format answer
    answer = f"{growth:.1f}%"

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)