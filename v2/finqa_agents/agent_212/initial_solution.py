import argparse
import json

def main(output_path: str):
    """Compute the portion (percentage) of new sites acquired or constructed during 2010 that are located in the United States (domestic)."""

    # Data extracted from the provided table in the scenario description.
    # Table columns: 2010, 2009, 2008
    # Rows: Domestic, International
    table_2010 = {
        "domestic": 947,
        "international": 6865
    }

    # Total new sites in 2010
    total_2010 = table_2010["domestic"] + table_2010["international"]

    # Portion located in the United States (domestic) as a percentage
    percentage_domestic = (table_2010["domestic"] / total_2010) * 100

    # Round to one decimal place as shown in the expected answer (12.1%)
    answer = f"{percentage_domestic:.1f}%"

    # Write the answer to the specified output file
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute portion of new sites in the US for 2010.")
    parser.add_argument("--output", required=True, help="Path to output file.")
    args = parser.parse_args()

    main(args.output)
