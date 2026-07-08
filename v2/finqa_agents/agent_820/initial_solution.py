import argparse
import re
import pathlib

table_text = """|( dollars in millions )|amounts due by period total|amounts due by period less than 1 year|amounts due by period 1 - 3years|amounts due by period 3 - 5years|amounts due by period more than5 years|
|-|-|-|-|-|-|
|long-term debt ( including interest )|$ 5342|428|1434|966|2514|
|operating leases|536|171|206|80|79|
|purchase obligations|746|655|71|14|6|
|total|$ 6624|1254|1711|1060|2599|"""

def clean_number(s: str) -> float:
    """Convert strings like '$ 5,342' into float 5342.0."""
    # Remove $ , commas, spaces
    s = s.replace("$", "").replace(",", "").strip()
    # Handle parentheses that would indicate negative numbers like (123)
    s = re.sub(r"[()]", "", s)
    if not s:
        return 0.0
    return float(s)

def extract_first_numeric_cell(row_name: str) -> float:
    """Extract the first numeric cell that follows the *row_name* in the markdown table."""
    # Escape row_name for literal match inside regex
    escaped = re.escape(row_name)
    # pattern: |row_name|VALUE|
    pattern = re.compile(rf"\|{escaped}\|([^|]+)\|")
    match = pattern.search(table_text)
    if not match:
        raise ValueError(f"Row '{row_name}' not found in table")
    raw_value = match.group(1)
    return clean_number(raw_value)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # Values we need
    long_term_debt = extract_first_numeric_cell("long-term debt ( including interest )")
    total_obligations = extract_first_numeric_cell("total")

    if total_obligations == 0:
        raise ZeroDivisionError("Total contractual obligations is zero, cannot compute percentage.")

    percentage = round(long_term_debt / total_obligations * 100)
    answer = f"{percentage}%"

    pathlib.Path(args.output).write_text(answer)

if __name__ == "__main__":
    main()
