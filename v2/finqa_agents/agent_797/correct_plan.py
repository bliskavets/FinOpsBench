import argparse
from tools import list_liquid_asset_items, get_senior_and_subordinated_debt, compute_percentage

def main():
    parser = argparse.ArgumentParser(description="Correct plan to compute 2017 liquid assets as % of debt using tools")
    parser.add_argument("--output", required=True, help="Path to the output file to write the answer")
    args = parser.parse_args()

    # Step 1: gather all liquid asset components for 2017
    asset_items = list_liquid_asset_items(2017)
    if not asset_items:
        raise ValueError("No liquid asset records found for 2017")

    total_liquid_assets = sum(value for _, value in asset_items)

    # Step 2: fetch the senior & subordinated debt figure as of 2017-12-31
    debt = get_senior_and_subordinated_debt(2017, "2017-12-31")

    # Step 3: compute the percentage (rounded to whole percent as per expected answer)
    answer = compute_percentage(total_liquid_assets, debt, precision=0)

    # Step 4: persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()