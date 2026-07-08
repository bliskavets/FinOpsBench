import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Data extracted from the provided table in the scenario description
    # (amounts in millions)
    financials = {
        "working capital": {
            2012: 1079.8,
            2011: 946.9,
        }
    }

    wc_2012 = financials["working capital"][2012]
    wc_2011 = financials["working capital"][2011]

    # Percentage change calculation
    pct_change = (wc_2012 - wc_2011) / wc_2011 * 100

    # Format to one decimal place as shown in the correct answer ("14.0%")
    answer = f"{pct_change:.1f}%"

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()