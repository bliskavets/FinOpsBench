import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()

    # Data extracted from the provided financial table in the scenario description
    # (values are in millions)
    net_earnings_by_year = {
        "2008": -2397,
        "2009": 119,
        "2010": 131,
        "2011": -100,
        "2012": 146,
    }

    total_assets_by_year = {
        "2008": 4821,
        "2009": 5097,
        "2010": 5270,
        "2011": 6069,
        "2012": 6392,
    }

    year = "2010"
    net_earnings = net_earnings_by_year[year]
    total_assets = total_assets_by_year[year]

    # Return on Assets (ROA) formula: (Net Earnings / Total Assets) * 100
    roa_percentage = (net_earnings / total_assets) * 100

    # Round to one decimal place (as is typical for such disclosures)
    roa_percentage = round(roa_percentage, 1)

    answer = f"{roa_percentage}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()