import argparse, re, sys, textwrap

def extract_reductions_values(table_str):
    """Parses the markdown-looking table and returns a dict {year: value}."""
    header_years = []
    reductions_values = {}

    for raw_line in table_str.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        # header with years: starts with '||'
        if line.startswith('||'):
            # example: ||2018|2017|2016|
            parts = [p.strip() for p in line.split('|') if p.strip()]
            # parts becomes ['2018', '2017', '2016']
            header_years = parts
        # reductions row: begins with '|reductions|'
        elif line.startswith('|reductions|'):
            parts = [p.strip() for p in line.split('|')]
            # parts looks like ['', 'reductions', '-40.6 ( 40.6 )', '-24.8 ( 24.8 )', '-10.8 ( 10.8 )', '']
            # remove first and last empty caused by leading and trailing '|'
            core_values = [p for p in parts if p and p != 'reductions']
            if not header_years:
                raise ValueError("Header years not parsed before reductions row.")
            if len(core_values) != len(header_years):
                raise ValueError("Number of values does not match number of years.")
            for year, value_str in zip(header_years, core_values):
                # Try to extract the absolute value from parentheses first
                m = re.search(r"\(([^)]+)\)", value_str)
                if m:
                    try:
                        val = float(m.group(1).replace('$', '').strip())
                    except ValueError:
                        val = None
                else:
                    # Fallback: take numeric part of the string
                    m2 = re.search(r"-?\$?\s*([0-9]+\.?[0-9]*)", value_str)
                    val = float(m2.group(1)) if m2 else None
                if val is None:
                    raise ValueError(f"Could not parse value from '{value_str}'")
                reductions_values[int(year)] = val
            break  # we've parsed the needed row
    return reductions_values


def calculate_percentage_increase(start_value, end_value):
    if start_value == 0:
        raise ZeroDivisionError("Start value is zero; cannot compute percentage increase.")
    return (end_value - start_value) / start_value * 100.0


def main():
    parser = argparse.ArgumentParser(description="Compute percent increase in reductions between 2016 and 2018.")
    parser.add_argument('--output', required=True, help='Path to write the answer string.')
    args = parser.parse_args()

    # Embedded table (as provided in the scenario)
    table = textwrap.dedent("""
        ||2018|2017|2016|
        |-|--|--|--|
        |balance at beginning of fiscal year|$ 219.1|$ 177.2|$ 100.2|
        |increases|50.8|54.3|24.8|
        |allowances related to purchase accounting ( 1 )|0.1|12.4|63.0|
        |reductions|-40.6 ( 40.6 )|-24.8 ( 24.8 )|-10.8 ( 10.8 )|
        |balance at end of fiscal year|$ 229.4|$ 219.1|$ 177.2|
    """)

    reductions = extract_reductions_values(table)
    try:
        value_2016 = reductions[2016]
        value_2018 = reductions[2018]
    except KeyError as e:
        sys.exit(f"Missing year in reductions data: {e}")

    percent_increase = calculate_percentage_increase(value_2016, value_2018)

    # Round to one decimal place as in the expected answer
    answer = f"{percent_increase:.1f}%"

    with open(args.output, 'w', encoding='utf-8') as f_out:
        f_out.write(answer)

if __name__ == '__main__':
    main()