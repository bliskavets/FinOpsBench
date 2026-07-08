import argparse
import re

def extract_numbers_from_row(row_line):
    """Given a table row line like '|pre-tax earnings|$ 5644|$ 4443|$ 6802|',
    return list of numeric values as floats in the order they appear (left -> right)."""
    # split by '|' but ignore the first empty due to starting pipe
    parts = row_line.strip().split('|')[1:-1]  # last split is '' because ending pipe
    # We only need numeric parts: skip the first which is the row name
    nums = []
    for p in parts[1:]:
        # Remove $ , and spaces
        cleaned = re.sub(r'[^0-9\.-]', '', p)
        if cleaned:
            nums.append(float(cleaned))
    return nums


def compute_growth_rate(earn_2011, earn_2010):
    return (earn_2011 - earn_2010) / earn_2010 * 100


def main(output_path):
    # Scenario description with embedded table (truncated to essential part for parsing)
    scenario = """
    |in millions|year ended december 2012|year ended december 2011|year ended december 2010|
    |-|-|-|-|
    |fixed income currency and commodities client execution|$ 9914|$ 9018|$ 13707|
    |equities client execution1|3171|3031|3231|
    |commissions and fees|3053|3633|3426|
    |securities services|1986|1598|1432|
    |total equities|8210|8262|8089|
    |total net revenues|18124|17280|21796|
    |operating expenses|12480|12837|14994|
    |pre-tax earnings|$ 5644|$ 4443|$ 6802|
    """

    # Find the line containing pre-tax earnings
    pre_tax_line = None
    for line in scenario.splitlines():
        if 'pre-tax earnings' in line.lower():
            pre_tax_line = line
            break

    if pre_tax_line is None:
        raise ValueError("Pre-tax earnings row not found in the scenario description.")

    nums = extract_numbers_from_row(pre_tax_line)
    if len(nums) != 3:
        raise ValueError("Expecting three numeric columns for pre-tax earnings (2012, 2011, 2010).")

    earn_2012, earn_2011, earn_2010 = nums

    growth_rate = compute_growth_rate(earn_2011, earn_2010)
    # Round to one decimal place to match expected format
    answer = f"{growth_rate:.1f}%"

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute growth rate in pre-tax earnings for 2011.")
    parser.add_argument('--output', required=True, help='Path to output file where the answer will be written.')
    args = parser.parse_args()
    main(args.output)
