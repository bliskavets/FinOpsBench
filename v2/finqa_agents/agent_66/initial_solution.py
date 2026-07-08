import json
import argparse
import sys

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Data extracted from the table in the scenario description
    doors_by_geo = {
        "united states and canada": 5943,
        "europe": 3919,
        "asia": 93,
        "total": 9955
    }

    europe_doors = doors_by_geo["europe"]
    total_doors = doors_by_geo["total"]

    # Calculate percentage of total represented by Europe
    percentage = round((europe_doors / total_doors) * 100)

    answer = f"{percentage}%"  # Format as percentage string

    # Write the answer to the requested output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
