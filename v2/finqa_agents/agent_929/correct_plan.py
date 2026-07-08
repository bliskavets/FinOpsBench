import argparse

from tools import fetch_amount_for_metric_year, compute_percentage


def solve_question() -> str:
    """Return the answer string for the percentage question."""
    year = 2014

    # 1) Get the relevant amounts from the database via the provided tools
    ficc_amount = fetch_amount_for_metric_year(
        "fixed income currency and commodities client execution", year
    )
    total_net_rev = fetch_amount_for_metric_year("total net revenues", year)

    # 2) Compute percentage share
    pct_value = compute_percentage(ficc_amount, total_net_rev)

    # 3) Format as an integer percentage string (e.g., "56%")
    return f"{round(pct_value)}%"


def main(output_path: str):
    answer = solve_question()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute correct answer using available tools.")
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the answer will be written."
    )
    args = parser.parse_args()
    main(args.output)
