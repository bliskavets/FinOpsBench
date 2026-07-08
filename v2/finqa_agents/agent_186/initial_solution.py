import argparse
import re

table_str = """
|( in millions )|december 312014|net inflows ( outflows )|acquisition ( 1 )|market change|fx impact|december 312015|
|-|-|-|-|-|-|-|
|asset allocation and balanced|$ 183032|$ 12926|$ 2014|$ -6731 ( 6731 )|$ -3391 ( 3391 )|$ 185836|
|target date/risk|128611|218|2014|-1308 ( 1308 )|-1857 ( 1857 )|125664|
|fiduciary|66194|3985|2014|627|-6373 ( 6373 )|64433|
|futureadvisor|2014|38|366|-1 ( 1 )|2014|403|
|multi-asset|$ 377837|$ 17167|$ 366|$ -7413 ( 7413 )|$ -11621 ( 11621 )|$ 376336|
"""


def extract_value(row_name: str, column_index: int = -1) -> float:
    """Extract numerical value (in millions) from the given row and column index from the markdown table."""
    pattern = rf"^\|\s*{re.escape(row_name)}\s*\|([^^|]*)"  # start of line with row name then capture first column value after it
    # Instead of tricky regex to jump columns, easier: iterate lines and split by '|'
    for line in table_str.splitlines():
        if not line.strip().startswith('|'):
            continue
        cells = [c.strip() for c in line.strip().split('|')][1:-1]  # split and drop first empty and last empty due to leading/trailing |
        if not cells:
            continue
        if cells[0].lower() == row_name.lower():
            target_cell = cells[column_index]
            # remove $ , commas, parentheses, spaces
            num = re.sub(r'[^0-9.-]', '', target_cell)
            try:
                return float(num)
            except ValueError:
                continue
    raise ValueError(f"Row '{row_name}' not found")


def compute_percentage() -> str:
    asset_value = extract_value('asset allocation and balanced')  # default last column
    multi_asset_value = extract_value('multi-asset')
    percentage = (asset_value / multi_asset_value) * 100
    # round to 2 decimal places as in correct answer
    return f"{percentage:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    answer = compute_percentage()

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()