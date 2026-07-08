import argparse
import re

SCENARIO = """
table of contents notes to consolidated financial statements of american airlines group inc .
secured financings are collateralized by assets , primarily aircraft , engines , simulators , rotable aircraft parts , airport leasehold rights , route authorities and airport slots .
at december 31 , 2015 , the company was operating 35 aircraft under capital leases .
leases can generally be renewed at rates based on fair market value at the end of the lease term for a number of additional years .
at december 31 , 2015 , the maturities of long-term debt and capital lease obligations are as follows ( in millions ) : .

----
Table:

|2016|$ 2266|
|-|-|
|2017|1598|
|2018|2134|
|2019|3378|
|2020|3587|
|2021 and thereafter|7844|
|total|$ 20807|
----

( a ) 2013 credit facilities on june 27 , 2013 , american and aag entered into a credit and guaranty agreement ( as amended , restated , amended and restated or otherwise modified , the 2013 credit agreement ) with deutsche bank ag new york branch , as administrative agent , and certain lenders that originally provided for a $ 1.9 billion term loan facility scheduled to mature on june 27 , 2019 ( the 2013 term loan facility ) and a $ 1.0 billion revolving credit facility scheduled to mature on june 27 , 2018 ( the 2013 revolving facility ) .
"""

def extract_table(text: str):
    """Parse the markdown-like table that is surrounded by '----' delimiters.

    The function returns a dict that maps the *lower-cased* label in the first
    column (e.g., '2019', 'total') to its numeric value as *float*.
    """
    # Split by the delimiter lines
    sections = text.split('----')
    if len(sections) < 2:
        # No table present
        return {}

    # The table content sits BETWEEN the two delimiter lines, i.e. index 1.
    # Index 0 -> text before the first delimiter
    # Index 1 -> table
    table_section = sections[1]

    # Keep only the lines that actually look like table rows (start with '|')
    rows = [ln.strip() for ln in table_section.splitlines() if ln.strip().startswith('|')]

    pattern = re.compile(r"\|(.*?)\|(.*?)\|")
    data = {}
    for row in rows:
        # Ignore the markdown header separator row like "|-|-|"
        if set(row.replace('|', '').replace('-', '')) == set():
            continue

        match = pattern.match(row)
        if not match:
            continue
        year_raw, amount_raw = match.groups()

        key = year_raw.strip().lower()
        # Strip everything that is not a digit or a dot
        amount_str = re.sub(r'[^0-9.]', '', amount_raw)
        if not amount_str:
            # Skip rows where we could not extract a number
            continue
        amount = float(amount_str)
        data[key] = amount
    return data

def calculate_percentage_for_2019(data: dict) -> str:
    """Return the 2019 amount as a percentage of the total, formatted like '16.2%'."""
    try:
        amount_2019 = data['2019']
        total = data['total']
    except KeyError as e:
        raise ValueError(f"Missing key in table data: {e}")

    percentage = amount_2019 / total * 100
    # The expected answer keeps one decimal place.
    return f"{round(percentage, 1)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the required percentage and write it to a file.")
    parser.add_argument('--output', required=True, help='Output file to write the answer')
    args = parser.parse_args()

    table_data = extract_table(SCENARIO)
    answer = calculate_percentage_for_2019(table_data)

    with open(args.output, 'w') as fp:
        fp.write(answer)


if __name__ == '__main__':
    main()
