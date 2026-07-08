import argparse
import re

# Scenario description and table provided in the prompt (only the part that is really
# needed for the calculation is included below so that the code can parse it).
SCENARIO_TABLE = """
||u.k .|u.s .|other|
|-|-|-|-|
|combined experience loss|$ 2012|$ 1219|$ 402|
|amortization period ( in years )|29|26|11 - 23|
|estimated 2014 amortization of loss|$ 53|$ 44|$ 10|
"""


def extract_combined_experience_loss(table_str: str) -> int:
    """Parse the markdown-like table and return the sum of the numbers that
    correspond to the *combined experience loss* row.
    """
    # Find the row that starts with "|combined experience loss"
    for line in table_str.splitlines():
        if line.strip().lower().startswith("|combined experience loss"):
            # Example line: |combined experience loss|$ 2012|$ 1219|$ 402|
            # Split by '|' and ignore empty first/last element because the line starts/ends with '|'
            parts = [p.strip() for p in line.split('|') if p.strip()]
            # parts[0] is the header text, the rest are the values with dollar signs
            numeric_parts = parts[1:]
            values = []
            for part in numeric_parts:
                # Remove any non-digit characters ( $, commas, spaces )
                cleaned = re.sub(r"[^0-9]", "", part)
                if cleaned:  # make sure we captured something
                    values.append(int(cleaned))
            # Return the total
            return sum(values)
    raise ValueError("Combined experience loss row not found in the table.")


def main():
    parser = argparse.ArgumentParser(description="Calculate total combined experience loss and output it to a file.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    total_loss = extract_combined_experience_loss(SCENARIO_TABLE)

    # Write the answer as a plain string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total_loss))


if __name__ == "__main__":
    main()
