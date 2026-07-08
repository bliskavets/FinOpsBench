import argparse
import re

SCENARIO_TABLE = """
|balance december 31 2007|$ 756703|
|-|-|
|additions during period 2014depreciation and amortization expense|101321|
|deductions during period 2014disposition and retirements of property|-11766 ( 11766 )|
|balance december 31 2008|846258|
|additions during period 2014depreciation and amortization expense|103698|
|deductions during period 2014disposition and retirements of property|-11869 ( 11869 )|
|balance december 31 2009|938087|
|additions during period 2014depreciation and amortization expense|108261|
|deductions during period 2014disposition and retirements of property|-11144 ( 11144 )|
|balance december 31 2010|$ 1035204|
"""

def _extract_number(cell: str) -> int:
    """Convert the cell text into a positive integer.
    Removes $, commas, parentheses and minus sign. Returns absolute value.
    """
    # Remove currency symbols, commas and spaces
    cell_clean = cell.replace("$", "").replace(",", " ")
    cell_clean = cell_clean.replace("(", " ").replace(")", " ")
    cell_clean = cell_clean.replace("-", " ")
    # Take the first number that appears
    match = re.search(r"\d+", cell_clean)
    if not match:
        raise ValueError(f"No number found in cell: {cell}")
    return int(match.group())

def compute_percentage_bigger():
    additions = []
    deductions = []
    for line in SCENARIO_TABLE.splitlines():
        line_lower = line.lower()
        if line_lower.startswith("|additions during period"):
            # second pipe separated cell contains the number
            parts = line.split("|")
            if len(parts) < 3:
                continue
            value_cell = parts[2]
            additions.append(_extract_number(value_cell))
        elif line_lower.startswith("|deductions during period"):
            parts = line.split("|")
            if len(parts) < 3:
                continue
            value_cell = parts[2]
            deductions.append(_extract_number(value_cell))
    # According to the schedule, lists are ordered chronologically for 2008, 2009, 2010
    # Index 1 corresponds to year 2009 (the second element)
    addition_2009 = additions[1]
    deduction_2009 = deductions[1]

    percentage_bigger = int(((addition_2009 / deduction_2009) - 1) * 100)
    return f"{percentage_bigger}%"

def main():
    parser = argparse.ArgumentParser(description="Compute the answer and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to the output file.")
    args = parser.parse_args()

    answer = compute_percentage_bigger()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()