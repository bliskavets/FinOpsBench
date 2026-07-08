import argparse
from tools import (
    get_quarter_names_for_year,
    get_high_price_for_year_and_quarter,
    compute_growth_rate,
)


def _find_september_quarter(year: int) -> str:
    """Return the exact quarter label that contains the word 'september'.

    The database stores full labels like ``"quarter ended september 30"``.
    This helper searches the list returned by ``get_quarter_names_for_year``
    and picks the one that mentions the month *september* (case-insensitive).
    """
    for q in get_quarter_names_for_year(year):
        if "september" in q.lower():
            return q
    raise ValueError(f"No september quarter found for year {year}.")


def main(output_path: str):
    # Identify the relevant quarter labels first (one hop of reasoning per year)
    q_2005 = _find_september_quarter(2005)
    q_2006 = _find_september_quarter(2006)

    # Retrieve their high prices via dedicated DB tools (second hop)
    high_2005 = get_high_price_for_year_and_quarter(2005, q_2005)
    high_2006 = get_high_price_for_year_and_quarter(2006, q_2006)

    # Compute growth rate (third hop)
    growth = compute_growth_rate(initial_price=high_2005, final_price=high_2006)

    # Format as percentage with one decimal place
    answer = f"{growth:.1f}%"

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)
