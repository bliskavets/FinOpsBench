import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    # Table extracted from the scenario description (manually copied for clarity)
    table = {
        "region_totals": {
            "eu": 13,
            "eema": 9,
            "asia": 13,
            "latin_america_canada": 11
        },
        "grand_total": 46
    }

    eu_facilities = table["region_totals"]["eu"]
    total_facilities = table["grand_total"]

    # Calculate the portion (%) of total facilities that are located in the EU
    portion = round(eu_facilities / total_facilities * 100, 1)  # rounded to one decimal place
    answer = f"{portion}%"  # Produce a human-readable percentage string

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
