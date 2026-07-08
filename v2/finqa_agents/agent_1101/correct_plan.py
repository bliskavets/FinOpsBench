import argparse
from tools import get_revenues_for_year, get_stockholders_equity_for_year


def main():
    # Step-1: retrieve 2000 revenues for <50%-owned subsidiaries
    revenues_2000 = get_revenues_for_year(2000)

    # Step-2: retrieve 2000 shareholders’ equity for the same scope
    equity_2000 = get_stockholders_equity_for_year(2000)

    # Step-3: compute the revenue-per-equity ratio
    ratio = revenues_2000 / equity_2000

    # Step-4: round to two decimals and format as a dollar amount
    formatted_answer = f"$ {ratio:.2f}"
    return formatted_answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    answer = main()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)
