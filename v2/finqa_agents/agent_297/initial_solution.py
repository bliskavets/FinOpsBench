import argparse, re, json, sys, textwrap, math

def extract_table_amounts(scenario_text):
    """Parse the simple markdown like table embedded in the scenario.
    Returns dict of year->amount (int, raw value, not in thousands)"""
    # locate the table region – lines containing "|" and year digits
    amounts = {}
    for line in scenario_text.splitlines():
        line = line.strip()
        # a line like "|2012|$ 3625459|" or possibly with commas
        if re.match(r"\|\d{4}\|", line):
            parts = [p.strip() for p in line.strip('|').split('|')]
            if len(parts) >= 2:
                year_str, amount_str = parts[0], parts[1]
                try:
                    year = int(year_str)
                except ValueError:
                    continue
                # Remove $ , and spaces
                amount_clean = re.sub(r'[\$,]', '', amount_str).strip()
                # amount is already "in thousands" according to the heading, keep raw integer
                try:
                    amount = int(amount_clean)
                except ValueError:
                    # sometimes the value might include spaces; fall back to int of joined digits
                    amount = int(re.sub(r'\D', '', amount_clean))
                amounts[year] = amount
    return amounts

def compute_percent_higher(value_big, value_small):
    return (value_big - value_small) / value_small * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The scenario text (condensed version, only the part containing the table).
    scenario_text = textwrap.dedent("""
    ||amount ( in thousands )|
    |-| -|
    |2009|$ 516019|
    |2010|$ 763036|
    |2011|$ 897367|
    |2012|$ 3625459|
    |2013|$ 579461|
    """)

    amounts = extract_table_amounts(scenario_text)

    # Specific years per the question
    amt_2012 = amounts.get(2012)
    amt_2011 = amounts.get(2011)
    if amt_2012 is None or amt_2011 is None:
        raise ValueError("Required years not found in parsed data")

    percent = compute_percent_higher(amt_2012, amt_2011)
    # Round to nearest whole percent as seems to be used in expected answer
    percent_rounded = round(percent)
    answer_str = f"{percent_rounded}%"

    # write answer
    with open(args.output, 'w') as f_out:
        f_out.write(answer_str)

if __name__ == '__main__':
    main()
