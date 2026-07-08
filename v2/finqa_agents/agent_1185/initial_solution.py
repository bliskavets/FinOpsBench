import argparse
import re


def main(output_path: str):
    # Multiline string of the table extracted from scenario description
    table_str = """
|rating equivalent december 31 ( in millions except ratios )|rating equivalent exposure net of all collateral|rating equivalent % (  % ) of exposure netof all collateral|exposure net of all collateral|% (  % ) of exposure netof all collateral|
|-|-|-|-|-|
|aaa/aaa to aa-/aa3|$ 11831|31% ( 31 % )|$ 11529|29% ( 29 % )|
|a+/a1 to a-/a3|7428|19|6919|17|
|bbb+/baa1 to bbb-/baa3|12536|32|13925|34|
|bb+/ba1 to b-/b3|6373|16|7397|18|
|ccc+/caa1 and below|723|2|645|2|
|total|$ 38891|100% ( 100 % )|$ 40415|100% ( 100 % )|
"""

    # Define the rating categories that correspond to junk bonds (below investment grade)
    junk_categories = {
        'bb+/ba1 to b-/b3',
        'ccc+/caa1 and below'
    }

    total_percent_2017 = 0

    # Iterate through each non-header row in the table
    for line in table_str.splitlines():
        line = line.strip()
        if not line.startswith('|') or line.startswith('|rating') or line.startswith('|-') or line.startswith('|total'):
            continue  # skip headers, separators, total row
        # Split the row into cells (ignore the leading and trailing '|')
        cells = [c.strip() for c in line.strip('|').split('|')]
        if len(cells) < 5:
            continue  # malformed row
        rating_category = cells[0].lower()
        if rating_category in junk_categories:
            # The 5th cell (index 4) contains the 2017 percentage value (maybe with % and other chars)
            percent_cell = cells[4]
            # Extract the first integer number from the percent cell
            match = re.search(r'(\d+)', percent_cell)
            if match:
                total_percent_2017 += int(match.group(1))

    answer = str(total_percent_2017)

    # Write the answer to the specified output file
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()
    main(args.output)
