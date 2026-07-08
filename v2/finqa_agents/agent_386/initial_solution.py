import argparse
import re

RAW_TABLE = """|( in millions )|unrealized holding gains ( losses ) on available-for-sale investments|deferred tax asset valuation allowance|unrealized holding gains ( losses ) on derivatives|prior service credits ( costs )|actuarial gains ( losses )|foreign currency translation adjustment|total|
|-|-|-|-|-|-|-|-|
|december 27 2014|$ 2459|$ 26|$ -423 ( 423 )|$ -47 ( 47 )|$ -1004 ( 1004 )|$ -345 ( 345 )|$ 666|
|other comprehensive income ( loss ) before reclassifications|-999 ( 999 )|2014|-298 ( 298 )|-2 ( 2 )|73|-187 ( 187 )|-1413 ( 1413 )|
|amounts reclassified out of accumulated other comprehensive income ( loss )|-93 ( 93 )|2014|522|10|67|2014|506|
|tax effects|382|-18 ( 18 )|-67 ( 67 )|-1 ( 1 )|-12 ( 12 )|17|301|
|other comprehensive income ( loss )|-710 ( 710 )|-18 ( 18 )|157|7|128|-170 ( 170 )|-606 ( 606 )|
|december 26 2015|1749|8|-266 ( 266 )|-40 ( 40 )|-876 ( 876 )|-515 ( 515 )|60|
|other comprehensive income ( loss ) before reclassifications|1170|2014|-26 ( 26 )|2014|-680 ( 680 )|-4 ( 4 )|460|
|amounts reclassified out of accumulated other comprehensive income ( loss )|-530 ( 530 )|2014|38|2014|170|2014|-322 ( 322 )|
|tax effects|-225 ( 225 )|-8 ( 8 )|-5 ( 5 )|2014|146|2014|-92 ( 92 )|
|other comprehensive income ( loss )|415|-8 ( 8 )|7|2014|-364 ( 364 )|-4 ( 4 )|46|
|december 31 2016|$ 2164|$ 2014|$ -259 ( 259 )|$ -40 ( 40 )|$ -1240 ( 1240 )|$ -519 ( 519 )|$ 106|"""


def clean_number(value: str) -> int:
    """Extract the first integer found in a messy cell value.

    Examples of supported inputs:
        "$ 666"                  -> 666
        "60"                     -> 60
        "-606 ( 606 )"           -> -606
        "$ -423 ( 423 )"         -> -423
    """
    # Remove $ and commas for easier matching
    raw = value.replace("$", "").replace(",", "")

    # Find the first occurrence of an integer (possibly with sign)
    match = re.search(r"[-]?\d+", raw)
    if not match:
        raise ValueError(f"Cannot parse numeric value from '{value}'")
    return int(match.group(0))


def extract_totals():
    """Return ending TOTAL values for 2014 and 2015 from the markdown table."""
    lines = [line for line in RAW_TABLE.splitlines() if line.startswith('|')]
    total_2014 = total_2015 = None

    for line in lines:
        # Split the markdown row into columns (first and last are relevant)
        cols = [c.strip() for c in line.strip('|').split('|')]
        if len(cols) < 8:
            continue  # malformed row
        row_name = cols[0].lower()
        total_cell = cols[-1]

        if row_name.startswith('december 27 2014'):
            total_2014 = clean_number(total_cell)
        elif row_name.startswith('december 26 2015'):
            total_2015 = clean_number(total_cell)

    if total_2014 is None or total_2015 is None:
        raise ValueError("Could not locate required rows for 2014 or 2015 totals.")

    return total_2014, total_2015


def compute_net_change() -> int:
    total_2014, total_2015 = extract_totals()
    return total_2015 - total_2014


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    result = str(compute_net_change())
    with open(args.output, 'w') as f:
        f.write(result)


if __name__ == '__main__':
    main()
