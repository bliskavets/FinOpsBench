import argparse

# Initial solution script to compute the share of non-cash expense (depreciation) in
# total operating expenses for the year 2014 using the figures provided in the
# scenario table.


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # -------------------- Data taken from the scenario table --------------------
    # For 2014 (all numbers are in millions)
    depreciation_2014 = 1904          # Depreciation is a non-cash expense
    total_operating_expenses_2014 = 15235
    # ---------------------------------------------------------------------------

    # Calculate the percentage share
    percentage = (depreciation_2014 / total_operating_expenses_2014) * 100

    # The question expects a formatted percentage value
    answer = f"{percentage:.1f}%"  # gives 12.5%

    # Write the answer to the designated output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
