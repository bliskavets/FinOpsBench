import argparse, re, json, sys, os

table_text = """||amount ( in thousands )|
|-|-|
|2018|$ 17188|
|2019|17188|
|2020|17188|
|2021|17188|
|2022|17188|
|years thereafter|240625|
|total|326565|
|less : amount representing interest|292209|
|present value of net minimum lease payments|$ 34356|"""

def extract_amount(label: str) -> int:
    """Extract the numeric amount (in thousands) corresponding to the given row label."""
    # build regex pattern for the row starting with |label|
    # allow possible leading/trailing spaces and case insensitive match
    pattern = rf"\|\s*{re.escape(label)}\s*\|([^|]+)\|"
    match = re.search(pattern, table_text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Row for label '{label}' not found in table.")
    number_part = match.group(1)
    # remove $ , spaces
    number_digits = re.sub(r"[^0-9]", "", number_part)
    if number_digits == "":
        raise ValueError(f"Could not parse numeric amount for label '{label}'.")
    return int(number_digits)

def compute_portion_due_within_12_months() -> str:
    due_next_year = extract_amount("2018")
    total_future_minimum = extract_amount("total")
    portion = due_next_year / total_future_minimum * 100  # percentage
    # round to one decimal place (consistent with 5.3%)
    portion_str = f"{portion:.1f}%"
    return portion_str

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file to write the answer")
    args = parser.parse_args()
    answer = compute_portion_due_within_12_months()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
