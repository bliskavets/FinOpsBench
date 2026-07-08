import argparse
from tools_augmented import (
    get_year_id,
    get_category_id_by_name,
    get_region_id,
    get_reserve_amount,
    compute_percentage,
)


def fetch_amount(year: int, category: str, region: str = "total") -> float:
    """Helper that stitches together the three-step lookup required by the
    augmented DB tools (year_id ➜ category_id ➜ region_id ➜ amount).
    """
    year_id = get_year_id(year)
    cat_id = get_category_id_by_name(category)
    region_id = get_region_id(region)
    return get_reserve_amount(year_id, cat_id, region_id)


def solve() -> str:
    """Derive the requested percentage using the augmented tool chain.

    Formula (all figures in mmboe):
        (Extensions & Discoveries 2014  +  PUD 2013)  /  PUD 2014  * 100
    """
    ext_disc_2014 = fetch_amount(2014, "extensions_and_discoveries")
    pud_2013 = fetch_amount(2013, "proved_undeveloped_reserves")
    pud_2014 = fetch_amount(2014, "proved_undeveloped_reserves")

    percent_val = compute_percentage(ext_disc_2014 + pud_2013, pud_2014)
    return f"{percent_val:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Correct augmented plan for Devon Energy PUD percentage question.")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    answer = solve()
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()