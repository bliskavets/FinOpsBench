import argparse, re, json, os, sys, math

description = """
|nonvested restricted stock at december 31 2006|1107455|$ 45.86|
|granted|852353|63.59|
|vested|-51206 ( 51206 )|56.93|
|forfeited|-63624 ( 63624 )|49.65|
|nonvested restricted stock at december 31 2007|1844978|$ 53.61|
"""

def extract_shares(row_name: str) -> int:
    """Extract integer share count for a given row name (e.g., 'granted' or 'vested') from the table description above."""
    # Build regex that matches a table row starting with the row_name between pipes
    pattern = rf"\|{row_name}\|([^|]+)\|"
    m = re.search(pattern, description, flags=re.IGNORECASE)
    if not m:
        raise ValueError(f"Row '{row_name}' not found in table.")
    raw_value = m.group(1).strip()
    # The share number can include minus sign, commas, parentheses, and spaces.
    # Remove everything except digits and commas, then parse int.
    # If there are two numbers (like '-51206 ( 51206 )') prefer the absolute one in parentheses.
    numbers = re.findall(r"\d[\d,]*", raw_value)
    if not numbers:
        raise ValueError(f"No numeric value found for row '{row_name}'.")
    # pick the first number if only one, otherwise pick the last which should be the absolute value.
    num_str = numbers[-1] if len(numbers) > 1 else numbers[0]
    num = int(num_str.replace(",", ""))
    return num

def compute_ratio():
    granted = extract_shares("granted")
    vested = extract_shares("vested")
    if vested == 0:
        raise ZeroDivisionError("Vested shares is zero, cannot compute ratio.")
    ratio = granted / vested
    # round to two decimals as per the expected answer format
    ratio_rounded = round(ratio + 1e-8, 2)  # tiny epsilon to avoid issues like 16.6499999
    return f"{ratio_rounded:.2f}".lstrip("0") if ratio_rounded >= 1 else f"{ratio_rounded:.2f}"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()

    answer = compute_ratio()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()