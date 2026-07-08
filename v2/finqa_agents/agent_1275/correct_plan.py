import argparse

from tools import (
    fetch_total_debt_repurchase_cost,
    fetch_component_debt_repurchase_cost,
)


def calculate_percentage(fiscal_year: int) -> str:
    """Compute the % share of swap-loss component in total debt repurchase costs."""
    # Step 1: fetch the aggregate 2005 debt-repurchase cost (in millions USD)
    total_cost_mn = fetch_total_debt_repurchase_cost(fiscal_year)

    # Step 2: fetch the specific component we care about
    component_name = "noncash interest rate swap losses"
    swap_losses_mn = fetch_component_debt_repurchase_cost(fiscal_year, component_name)

    # Step 3: compute percentage and format the answer
    percentage = round((swap_losses_mn / total_cost_mn) * 100, 1)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute required percentage answer.")
    parser.add_argument("--output", required=True, help="File to write the answer string to.")
    args = parser.parse_args()

    answer = calculate_percentage(2005)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()