import argparse
import re

scenario_text = """
108 / sl green realty corp .
2017 annual report espp provides for eligible employees to purchase the common stock at a purchase price equal to 85% ( 85 % ) of the lesser of ( 1 ) a0the market value of the common stock on the first day of the offer- ing period or ( 2 ) a0the market value of the common stock on the last day of the offering period .
...
|balance at december 31 2014|$ -9498 ( 9498 )|$ -95 ( 95 )|$ 2613|$ -6980 ( 6980 )|
|other comprehensive loss before reclassifications|-11143 ( 11143 )|-1714 ( 1714 )|-610 ( 610 )|-13467 ( 13467 )|
|amounts reclassified from accumulated other comprehensive income|10481|1217|2014|11698|
|balance at december 31 2015|-10160 ( 10160 )|-592 ( 592 )|2003|-8749 ( 8749 )|
|other comprehensive income before reclassifications|13534|1160|3517|18211|
|amounts reclassified from accumulated other comprehensive income|9222|3453|2014|12675|
|balance at december 31 2016|12596|4021|5520|22137|
|other comprehensive ( loss ) income before reclassifications|-1618 ( 1618 )|233|-1348 ( 1348 )|-2733 ( 2733 )|
|amounts reclassified from accumulated other comprehensive income|1564|766|-3130 ( 3130 )|-800 ( 800 )|
|balance at december 31 2017|$ 12542|$ 5020|$ 1042|$ 18604|
..."""

# Patterns to capture the table row for 2014 and 2017 and extract the Total column (4th captured group)
row_patterns = {
    2014: re.compile(r"\|balance at december 31 2014\|([^|]+)\|([^|]+)\|([^|]+)\|([^|]+)\|", re.IGNORECASE),
    2017: re.compile(r"\|balance at december 31 2017\|([^|]+)\|([^|]+)\|([^|]+)\|([^|]+)\|", re.IGNORECASE),
}

def extract_first_number(cell: str) -> float:
    """Return the first signed number that appears in the cell string."""
    # Remove commas
    cell = cell.replace(',', '')
    m = re.search(r"[-]?\d+\.?\d*", cell)
    if not m:
        raise ValueError(f"No numeric value found in cell: {cell}")
    return float(m.group())

def get_total_for_year(year):
    pattern = row_patterns[year]
    m = pattern.search(scenario_text)
    if not m:
        raise ValueError(f"Row for year {year} not found in scenario text")
    total_cell = m.group(4)  # fourth capture is total column
    return extract_first_number(total_cell)

def compute_net_change(start_year: int, end_year: int) -> float:
    start_val = get_total_for_year(start_year)
    end_val = get_total_for_year(end_year)
    return end_val - start_val

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    net_change = compute_net_change(2014, 2017)
    # The expected answer is an integer, but convert carefully
    if net_change.is_integer():
        answer = str(int(net_change))
    else:
        answer = str(net_change)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()