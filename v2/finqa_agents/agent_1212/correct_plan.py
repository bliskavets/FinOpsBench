import argparse
from tools import get_revenue_for_segment, calculate_percentage


def main():
    parser = argparse.ArgumentParser(description="Compute what percent of 2006 total revenues came from merchant services.")
    parser.add_argument("--output", required=True, help="Path to file where the final answer string should be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Pull the two numbers we need from the database via the tools.
    # ------------------------------------------------------------------
    year = 2006
    merchant_services_rev = get_revenue_for_segment(year, "merchant services")
    total_revenues = get_revenue_for_segment(year, "total revenues")

    # ------------------------------------------------------------------
    # Step-2: Turn those two numbers into a percentage using the helper tool.
    # ------------------------------------------------------------------
    answer = calculate_percentage(merchant_services_rev, total_revenues, round_to_whole=True)

    # ------------------------------------------------------------------
    # Step-3: Persist the answer so the evaluation harness can pick it up.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
