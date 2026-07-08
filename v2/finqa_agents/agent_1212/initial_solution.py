import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Output file path to write answer")
    args = parser.parse_args()

    # Table data extracted from the scenario description.
    # Monetary values are in thousands and already stripped of $ and commas for convenience.
    table_2006 = {
        "domestic direct": 481273,
        "canada": 208126,
        "asia-pacific": 2014,
        "central and eastern europe": 47114,
        "domestic indirect and other": 51987,
        "merchant services": 788500,
        "domestic": 109067,
        "europe": 10489,
        "money transfer": 119556,
        "total revenues": 908056,
    }

    # Retrieve necessary figures
    merchant_services_rev = table_2006["merchant services"]
    total_revenues = table_2006["total revenues"]

    # Calculate percentage representation
    percentage = (merchant_services_rev / total_revenues) * 100

    # Round to nearest whole number as shown in the report (they usually round to whole percent)
    percentage_rounded = round(percentage)

    answer = f"{percentage_rounded}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
