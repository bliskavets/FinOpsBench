import argparse
from tools import (
    list_available_indices,
    retrieve_index_value,
    compute_return_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the 5-year return of the S&P 500 index using the available tools."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the final answer will be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover which indices are present (demonstrates multi-hop usage)
    # ------------------------------------------------------------------
    indices = list_available_indices()
    # Locate the canonical name (the DB may store different capitalisation)
    sp500_name = next(idx for idx in indices if idx.lower() == "s&p 500")

    # ------------------------------------------------------------------
    # 2. Pull the cumulative values for the two endpoints (2010 → 2015)
    # ------------------------------------------------------------------
    initial_value = retrieve_index_value(sp500_name, 2010)
    final_value = retrieve_index_value(sp500_name, 2015)

    # ------------------------------------------------------------------
    # 3. Compute the percentage return
    # ------------------------------------------------------------------
    five_year_return = compute_return_percentage(initial_value, final_value)

    # ------------------------------------------------------------------
    # 4. Format exactly as in the ground-truth answer (two decimals + "%")
    # ------------------------------------------------------------------
    answer = f"{five_year_return:.2f}%"

    # Persist the answer for the evaluation harness
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
