import argparse, re, json, sys, os, math

def extract_balance_values(text: str):
    """Extract the balance at end of year for 2017 and 2016 from the markdown table."""
    # Find the row that starts with "|balance at end of year"
    pattern = re.compile(r"\|\s*balance at end of year\s*\|([^\n]+)")
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find the balance row in the provided text.")

    # Split the captured group by pipe to isolate the three columns (2017, 2016, 2015)
    row_content = match.group(1)
    # Ensure trailing '|' removed
    row_content = row_content.rstrip('|')
    columns = [col.strip() for col in row_content.split('|')]
    if len(columns) < 3:
        raise ValueError("Unexpected number of columns extracted from the balance row.")

    def parse_money(value_str):
        # Remove dollar signs, spaces, parentheses, commas
        cleaned = re.sub(r"[\$\s,]", "", value_str)
        # If in parentheses (negative), treat accordingly
        negative = cleaned.startswith('(') and cleaned.endswith(')')
        if negative:
            cleaned = cleaned[1:-1]
        try:
            num = float(cleaned)
            if negative:
                num = -num
            return num
        except ValueError:
            raise ValueError(f"Could not convert '{value_str}' to float.")

    value_2017 = parse_money(columns[0])
    value_2016 = parse_money(columns[1])
    return value_2017, value_2016


def compute_percentage_change(new, old):
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser(description="Initial solution for percentage change question")
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # The scenario text (including the table). In a real setting, this would be provided separately,
    # but for deterministic calculation we embed it here.
    scenario_text = """
    |( millions )|2017|2016|2015|
    |-|-|-|-|
    |balance at beginning of year|$ 75.9|$ 74.6|$ 78.7|
    |additions based on tax positions related to the current year|3.2|8.8|5.8|
    |additions for tax positions of prior years|-|2.1|0.9|
    |reductions for tax positions of prior years|-4.9 ( 4.9 )|-1.0 ( 1.0 )|-8.8 ( 8.8 )|
    |reductions for tax positions due to statute of limitations|-14.0 ( 14.0 )|-5.5 ( 5.5 )|-1.6 ( 1.6 )|
    |settlements|-10.8 ( 10.8 )|-2.0 ( 2.0 )|-4.2 ( 4.2 )|
    |assumed in connection with acquisitions|10.0|-|8.0|
    |foreign currency translation|2.1|-1.1 ( 1.1 )|-4.2 ( 4.2 )|
    |balance at end of year|$ 61.5|$ 75.9|$ 74.6|
    """

    val_2017, val_2016 = extract_balance_values(scenario_text)
    pct_change = compute_percentage_change(val_2017, val_2016)

    # Round to one decimal place following typical financial reporting rules
    pct_change_rounded = round(pct_change, 1)

    answer = f"{pct_change_rounded:+.1f}%"  # include sign as in -19.0%

    # Write answer
    with open(args.output, 'w') as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()
