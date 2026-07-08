import argparse, re, textwrap, json, os, sys

def extract_numbers_from_row(row: str):
    # Extract all numbers (including negatives, decimals) from the row
    nums = re.findall(r"-?\d+\.\d+", row)
    # Convert to float, take absolute value because the table shows negatives for liabilities
    return [abs(float(n)) for n in nums]


def get_total_current_liabilities(table_text: str):
    for line in table_text.splitlines():
        if "total current liabilities" in line.lower():
            nums = extract_numbers_from_row(line)
            if len(nums) >= 2:
                # According to the markdown table the first numeric corresponds to 2007, second to 2006
                return nums[0], nums[1]
    raise ValueError("Row for total current liabilities not found or insufficient numbers extracted.")


def compute_percentage_change(value_2007: float, value_2006: float) -> float:
    return (value_2007 - value_2006) / value_2006 * 100.0


def main(output_path: str):
    # Embedded table (only part that matters for computation). In a real scenario this may be read from a file
    table_text = textwrap.dedent("""
    |( amounts in millions ) ad|2007|2006|
    |-| -| -|
    |cash and cash equivalents|$ 93.0|$ 63.4|
    |accounts receivable 2013 net of allowances|586.9|559.2|
    |inventories|322.4|323.0|
    |other current assets|185.1|167.6|
    |total current assets|1187.4|1113.2|
    |accounts payable|-171.6 ( 171.6 )|-178.8 ( 178.8 )|
    |notes payable and current maturities of long-term debt|-15.9 ( 15.9 )|-43.6 ( 43.6 )|
    |other current liabilities|-451.7 ( 451.7 )|-459.6 ( 459.6 )|
    |total current liabilities|-639.2 ( 639.2 )|-682.0 ( 682.0 )|
    |total working capital|$ 548.2|$ 431.2|
    """)

    liab_2007, liab_2006 = get_total_current_liabilities(table_text)
    pct_change = compute_percentage_change(liab_2007, liab_2006)
    # Round to one decimal place as in the expected answer
    answer = f"{pct_change:.1f}%"

    # Write answer
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file that will contain the answer")
    args = parser.parse_args()

    main(args.output)