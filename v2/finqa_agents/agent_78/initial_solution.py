import argparse
import re

SCENARIO_TABLE = """
|balance december 31 2006|$ 740507|
|-|-|
|additions during period 2014depreciation and amortization expense|96454|
|deductions during period 2014disposition and retirements of property|-80258 ( 80258 )|
|balance december 31 2007|756703|
|additions during period 2014depreciation and amortization expense|101321|
|deductions during period 2014disposition and retirements of property|-11766 ( 11766 )|
|balance december 31 2008|846258|
|additions during period 2014depreciation and amortization expense|103.698|
|deductions during period 2014disposition and retirements of property|-11869 ( 11869 )|
|balance december 31 2009|$ 938087|
"""

def _clean_number(num_str: str) -> int:
    """Convert a numerical string that may contain $, commas, dots used as thousand separators
    or other non-digit characters into an integer.
    For the purposes of this dataset a dot is used as a thousands separator (e.g. 103.698),
    so we strip both commas and dots.
    """
    # remove currency sign and whitespaces
    num_str = num_str.replace("$", "").strip()
    # Remove everything inside parentheses (used for negative sign presentation)
    num_str = re.sub(r"\(.*?\)", "", num_str)
    # Remove commas, periods, and spaces
    num_str = num_str.replace(",", "").replace(".", "").replace(" ", "")
    if num_str == "":
        return 0
    return int(num_str)


def compute_average_additions(table_markdown: str) -> int:
    """Extract rows that correspond to 'additions during period' and compute the average value."""
    additions = []
    for line in table_markdown.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue  # not a table row
        # Split on '|' keeping content between the first and second pipe (row title and value)
        parts = [p.strip() for p in line.split("|") if p.strip()]
        if len(parts) != 2:
            continue  # skip separator rows like |-|-|
        label, value_str = parts
        if label.lower().startswith("additions during period"):
            num = _clean_number(value_str)
            additions.append(num)
    if not additions:
        raise ValueError("No additions rows found in table.")
    average = sum(additions) // len(additions)
    return average


def main():
    parser = argparse.ArgumentParser(description="Compute average additions from scenario table")
    parser.add_argument("--output", required=True, help="Output file to write the answer")
    args = parser.parse_args()

    answer = compute_average_additions(SCENARIO_TABLE)

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(answer))

if __name__ == "__main__":
    main()
