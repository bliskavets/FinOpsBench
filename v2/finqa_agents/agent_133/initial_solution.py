import argparse, re, json, sys, math

def extract_numbers(row):
    """Given a markdown table row string, return numeric values for 2012 and 2011 as floats"""
    # Row pattern: |property and casualty insurance subsidiaries|7645|7412|
    parts = [p.strip() for p in row.strip().strip('|').split('|')]
    if len(parts) < 3:
        return None, None
    try:
        # remove $ and commas
        n2012 = float(parts[1].replace('$','').replace(',','').strip())
        n2011 = float(parts[2].replace('$','').replace(',','').strip())
        return n2012, n2011
    except ValueError:
        return None, None

def compute_growth_rate(value_new, value_old):
    return (value_new - value_old) / value_old * 100.0

def main(output_path):
    scenario = """
    table of contents statutory surplus the table below sets forth statutory surplus for the company 2019s insurance companies as of december 31 , 2012 and 2011: .

    ----
    Table:

    ||2012|2011|
    |-|-|-|
    |u.s . life insurance subsidiaries includes domestic captive insurance subsidiaries|$ 6410|$ 7388|
    |property and casualty insurance subsidiaries|7645|7412|
    |total|$ 14055|$ 14800|
    ----
    """

    # Find the table rows
    table_rows = re.findall(r"\|.*?\|.*?\|.*?\|", scenario)
    val2012 = val2011 = None
    for row in table_rows:
        # Check if the row refers to property and casualty insurance subsidiaries
        if re.search(r"property and\s+casualty\s+insurance\s+subsidiaries", row, re.I):
            val2012, val2011 = extract_numbers(row)
            break

    if val2012 is None or val2011 is None:
        raise ValueError("Could not find the required numbers in the scenario text.")

    growth_rate = compute_growth_rate(val2012, val2011)
    # Round to one decimal place as in expected answer 3.1%
    growth_rate_rounded = round(growth_rate, 1)
    answer = f"{growth_rate_rounded}%"

    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    main(args.output)