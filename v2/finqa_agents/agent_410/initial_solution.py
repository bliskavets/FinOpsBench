import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored")
    args = parser.parse_args()

    # Values extracted from the contractual-obligations table in the scenario description.
    # All values are expressed in millions of dollars.
    property_casualty_total = 21885  # Total contractual obligations for Property & Casualty
    property_casualty_lt1y = 5777    # Obligations due in less than 1 year

    # Calculate the percentage
    pct = (property_casualty_lt1y / property_casualty_total) * 100

    # Round to one decimal place, matching the presentation style from the answer key
    answer = f"{pct:.1f}%"

    # Write the answer to the designated output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()