import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Data extracted from the table inside the scenario description.
    # All figures are in thousands of dollars, exactly as presented.
    data_2011 = {
        "prepaid income tax": 31384,
        "prepaid operating ground leases": 49585,
        "value added tax and other consumption tax receivables": 81276,
        "prepaid assets": 28031,
        "other miscellaneous current assets": 59997,
        "balance": 250273,  # Total prepaid and other current assets
    }

    # Identify tax-related assets for 2011. Both of the following captions are tax related.
    tax_related_keys = [
        "prepaid income tax",
        "value added tax and other consumption tax receivables",
    ]

    tax_related_total = sum(data_2011[k] for k in tax_related_keys)
    total_current_assets_prepaids = data_2011["balance"]

    # Calculate the proportion and convert to percentage.
    proportion = tax_related_total / total_current_assets_prepaids
    percentage = round(proportion * 100)  # The narrative answer is expressed as an integer percentage.

    answer = f"{percentage}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()