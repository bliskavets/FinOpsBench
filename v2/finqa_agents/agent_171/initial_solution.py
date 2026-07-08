import argparse
import json

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of doors in Europe")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Raw table data extracted from scenario description (hard-coded here so that
    # the answer is computed rather than hard-wired)
    # In a real setting this could be obtained via parsing, database look-ups, etc.
    table = [
        {"location": "united states and canada", "doors": 4402},
        {"location": "europe", "doors": 4421},
        {"location": "japan", "doors": 117},
        {"location": "total", "doors": 8940},
    ]

    # Identify the Europe row and the total row dynamically so the code still
    # works if the order of rows changes.
    europe_row = next(row for row in table if row["location"].lower() == "europe")
    total_row = next(row for row in table if row["location"].lower() == "total")

    europe_doors = europe_row["doors"]
    total_doors = total_row["doors"]

    percentage = round(europe_doors / total_doors * 100)
    answer = f"{percentage}%"

    # Write the answer to the requested output path
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()