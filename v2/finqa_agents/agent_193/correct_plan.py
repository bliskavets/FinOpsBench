import argparse
from tools import get_capital_plan_total, get_ptc_expenditure


def compute_percentage(total_billions: float, ptc_millions: float) -> float:
    """Return percentage of capital plan allocated to PTC, rounded to one decimal."""
    total_millions = total_billions * 1_000  # convert billions → millions
    pct = (ptc_millions / total_millions) * 100
    return round(pct, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute 2015 PTC share of capital plan using tools.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # Step-1: Fetch raw figures via the provided abstraction tools
    # --------------------------------------------------------------
    total_2015_billions = get_capital_plan_total(2015)   # in billions
    ptc_2015_millions = get_ptc_expenditure(2015)        # in millions

    # --------------------------------------------------------------
    # Step-2: Compute the requested metric
    # --------------------------------------------------------------
    percentage = compute_percentage(total_2015_billions, ptc_2015_millions)
    answer = f"{percentage}%"

    # --------------------------------------------------------------
    # Step-3: Persist result
    # --------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()