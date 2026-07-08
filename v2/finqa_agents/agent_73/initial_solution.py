import re
import argparse
from pathlib import Path

def extract_total_employees(text: str) -> int:
    """Extracts the total number of employees mentioned in the scenario text.
    Assumes a phrase like "employed 4742 people" appears in the text."""
    # Look for a number followed by the word "people"
    match = re.search(r"employed\s+([0-9,]+)\s+people", text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Total employees not found in the scenario description.")
    # Remove any thousands separator commas and convert to int
    return int(match.group(1).replace(",", ""))


def extract_union_employees(table_markdown: str, union_name: str) -> int:
    """Parses a Markdown table and returns the number of employees for the given union."""
    # Split into lines and keep only those that start with a pipe (|) but are not header separators
    rows = [line.strip() for line in table_markdown.strip().splitlines() if line.strip().startswith("|")]
    if len(rows) < 2:
        raise ValueError("Table appears to be empty or malformed.")

    # The first two rows are header and separator (|---|).
    data_rows = rows[2:]
    for row in data_rows:
        # Remove leading and trailing pipe then split
        parts = [cell.strip() for cell in row.strip("|").split("|")]
        if len(parts) < 2:
            continue  # malformed row
        union, employees_str = parts[0].lower(), parts[1]
        if union == union_name.lower():
            return int(re.sub(r"[^0-9]", "", employees_str))

    raise ValueError(f"Union '{union_name}' not found in the table.")


def compute_percentage(part: int, whole: int) -> str:
    """Returns the percentage (rounded to nearest whole number) as a string with % sign."""
    if whole == 0:
        raise ZeroDivisionError("Whole cannot be zero when computing percentage.")
    percentage = round((part / whole) * 100)
    return f"{percentage}%"


def main(output_path: Path):
    # Scenario description (truncated to relevant parts for clarity)
    scenario_text = (
        "employees we employed 4742 people at january 31 , 2009 , including 739 people employed by kansas gas service , "
        "who were subject to collective bargaining contracts ."
    )

    # Markdown representation of the table from the prompt
    table_markdown = (
        "|union|employees|contract expires|\n"
        "|-|-|-|\n"
        "|united steelworkers of america|414|june 30 2009|\n"
        "|international union of operating engineers|13|june 30 2009|\n"
        "|international brotherhood of electrical workers|312|june 30 2010|"
    )

    total_employees = extract_total_employees(scenario_text)
    ibew_employees = extract_union_employees(table_markdown, "international brotherhood of electrical workers")
    answer = compute_percentage(ibew_employees, total_employees)

    output_path.write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=str, required=True, help="Path to output file where answer will be written.")
    args = parser.parse_args()

    main(Path(args.output))
