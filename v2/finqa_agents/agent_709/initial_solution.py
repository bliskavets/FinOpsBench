import argparse, re, json, sys, textwrap

def extract_amount(value_str: str) -> int:
    """Convert a monetary string like "$ 82653000" to integer 82653000."""
    # Remove anything that is not digit
    digits = re.sub(r"[^0-9]", "", value_str)
    return int(digits)


def parse_table(table_text: str):
    """Very ad-hoc parser for the markdown-like table we have in the scenario."""
    lines = [ln.strip() for ln in table_text.strip().splitlines() if ln.strip()]
    # The first line contains the header separator with pipes – skip header index line (||july 1 2006|july 2 2005|)
    # The second line is the separator (|-|-|-|)
    # Remaining lines hold rows.
    rows = []
    for ln in lines[2:]:
        # Expect: |funds deposited in insurance trusts|$ 82653000|$ 80410000|
        if not ln.startswith('|'):
            continue
        parts = [p.strip() for p in ln.strip('|').split('|')]
        if len(parts) < 3:
            continue
        label, july_1_2006_val, _ = parts[:3]
        rows.append((label.lower(), july_1_2006_val))
    return {label: extract_amount(val) for label, val in rows}


def main():
    # Raw scenario fragment that contains the markdown table.  In a real setting this string could be loaded
    # from the scenario file; here we hard-code the minimal necessary fragment to stay fully self-contained.
    scenario_table = textwrap.dedent("""
    ||july 1 2006|july 2 2005|
    |-|-|-|
    |funds deposited in insurance trusts|$ 82653000|$ 80410000|
    |escrow funds related to acquisitions|19621000|21321000|
    |total|$ 102274000|$ 101731000|
    """)

    data = parse_table(scenario_table)
    funds_insurance = data['funds deposited in insurance trusts']
    total_restricted_cash = data['total']

    percentage = round(funds_insurance / total_restricted_cash * 100)
    answer_str = f"{percentage}%"

    # cli boilerplate
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    with open(args.output, 'w') as f:
        f.write(answer_str)

if __name__ == '__main__':
    main()
