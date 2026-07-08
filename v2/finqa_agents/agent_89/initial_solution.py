import argparse, re, sys, textwrap

description = textwrap.dedent("""
|december 31,|annual maturities ( in millions )|
|-|-|
|2012|$ 2152|
|2013|1389|
|2014|1697|
|2015|851|
|2016|2301|
|thereafter|7698|
|total non-recourse debt|$ 16088|
""")

def extract_number(cell: str) -> int:
    """Extract an integer number from a table cell like '$ 2152'"""
    num_match = re.search(r"[-+]?\d[\d,]*", cell)
    if not num_match:
        raise ValueError(f"Could not find number in cell: {cell}")
    return int(num_match.group(0).replace(",", ""))

def compute_percentage(table_str: str, year: str) -> int:
    """Compute the rounded percentage of total non-recourse debt due in a given year."""
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip().startswith('|')]
    target_amount = None
    total_amount = None

    for ln in lines:
        # split by '|' and remove empties
        parts = [p.strip() for p in ln.split('|') if p.strip()]
        if len(parts) < 2:
            continue
        label, value = parts[0].lower(), parts[1]
        if label == year:
            target_amount = extract_number(value)
        elif label.startswith('total'):
            total_amount = extract_number(value)

    if target_amount is None or total_amount is None:
        raise ValueError("Required data not found in table")

    percentage = round(target_amount / total_amount * 100)
    return percentage

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    percent = compute_percentage(description, '2015')
    answer = f"{percent}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
