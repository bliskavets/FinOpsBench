import argparse
import tools  # Import the helper utilities exposed as tools


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of property and equipment and other assets among total assets.")
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # 1. Fetch the amount for the specific asset we are interested in.
    target_label = "property and equipment and other assets"
    target_amount = tools.get_asset_amount(target_label)

    # 2. Gather every positive-valued asset to build the total-asset denominator.
    positive_assets = tools.list_positive_assets()  # returns list of (name, amount)
    total_assets = tools.sum_amounts([amt for _, amt in positive_assets])

    # 3. Compute the percentage using the helper utility (keeps formatting consistent).
    percentage_str = tools.calculate_percentage(target_amount, total_assets, precision=2)

    # 4. Persist the final answer.
    with open(args.output, "w") as f:
        f.write(percentage_str)


if __name__ == "__main__":
    main()
