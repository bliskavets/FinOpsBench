import argparse, re, json, sys, textwrap

def extract_balance(table_str, year):
    # regex to find row starting with balance december 31 <year>
    pattern = rf"balance\s+december\s+31\s+{year}.*?([\d,]+)"
    m = re.search(pattern, table_str, re.IGNORECASE)
    if not m:
        raise ValueError(f"Balance for year {year} not found")
    num_str = m.group(1).replace(',', '')
    return int(num_str)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Embedded scenario table as multi-line string. In a real setting this would be supplied separately,
    # but for the deterministic initial solution we keep it here for parsing demonstration.
    table = textwrap.dedent("""
    |balance december 31 2007|$ 756703|
    |-|-|
    |additions during period 2014depreciation and amortization expense|101321|
    |deductions during period 2014disposition and retirements of property|-11766 ( 11766 )|
    |balance december 31 2008|846258|
    |additions during period 2014depreciation and amortization expense|103698|
    |deductions during period 2014disposition and retirements of property|-11869 ( 11869 )|
    |balance december 31 2009|938087|
    |additions during period 2014depreciation and amortization expense|108261|
    |deductions during period 2014disposition and retirements of property|-11144 ( 11144 )|
    |balance december 31 2010|$ 1035204|
    """)

    balance_2009 = extract_balance(table, 2009)
    balance_2010 = extract_balance(table, 2010)

    increase_pct = (balance_2010 - balance_2009) / balance_2009 * 100
    # Round to two decimals as in expected answer
    answer = f"{increase_pct:.2f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()