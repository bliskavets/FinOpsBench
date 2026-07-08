import argparse
import re


def extract_sales_increase(table_text: str, year1: str, year2: str) -> int:
    """Extract the sales increase between year1 and year2 from the markdown table."""
    # Normalize spaces
    lines = [ln.strip() for ln in table_text.strip().splitlines() if ln.strip()]

    # Find header to know index of each year
    header_line = None
    for ln in lines:
        if ln.startswith("|in millions"):
            header_line = ln
            break
    if header_line is None:
        raise ValueError("Header line not found in table text")

    headers = [h.strip() for h in header_line.strip('|').split('|')]
    if year1 not in headers or year2 not in headers:
        raise ValueError(f"Years {year1} or {year2} not found in headers {headers}")

    idx_year1 = headers.index(year1)
    idx_year2 = headers.index(year2)

    # Find the sales row
    sales_line = None
    for ln in lines:
        if ln.lower().startswith("|sales"):
            sales_line = ln
            break
    if sales_line is None:
        raise ValueError("Sales line not found in table text")

    cells = [c.strip() for c in sales_line.strip('|').split('|')]

    def parse_money(cell):
        # remove $ , commas , spaces
        num_str = re.sub(r'[\$, ]', '', cell)
        return int(num_str)

    sales_year1 = parse_money(cells[idx_year1])
    sales_year2 = parse_money(cells[idx_year2])

    return sales_year1 - sales_year2


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Scenario table (extracted from the scenario description)
    table_text = """
    |in millions|2009|2008|2007|
    |-|-|-|-|
    |sales|$ 8890|$ 7690|$ 5245|
    |operating profit|761|390|374|
    """

    increase = extract_sales_increase(table_text, year1='2008', year2='2007')

    with open(args.output, 'w') as f:
        f.write(str(increase))


if __name__ == '__main__':
    main()
