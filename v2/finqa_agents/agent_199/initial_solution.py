import argparse, re, json, sys, textwrap

def extract_number(value_str):
    """Convert a money or numeric string like '$ 11394' or '11394' or '$ 2.38 billion' to float (in millions)."""
    value_str = value_str.strip()
    # Remove dollar signs and commas and spaces
    value_str = value_str.replace('$', '').replace(',', '').strip()
    # Some values might include the word "million" but in our table they are numeric already
    try:
        return float(value_str)
    except ValueError:
        # If parsing fails, try to handle billion/million words
        match = re.match(r"([0-9.]+)\s*(billion|million)", value_str, re.I)
        if match:
            num = float(match.group(1))
            scale = match.group(2).lower()
            return num * (1000 if scale == 'billion' else 1)
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Raw table as given in prompt (trimmed to include useful rows)
    table = textwrap.dedent("""
    |as of december 31 2011 ( in millions )|payments due by period total|payments due by period less than 1 year|payments due by period 1-3 years|payments due by period 4-5 years|payments due by period over 5 years|
    |-|-|-|-|-|-|
    |long-term debt ( 1 )|$ 9276|$ 1973|$ 1169|$ 1944|$ 4190|
    |operating leases|1129|237|389|228|275|
    |capital lease obligations|989|68|136|138|647|
    |total contractual cash obligations|$ 11394|$ 2278|$ 1694|$ 2310|$ 5112|
    """)

    # Find the row starting with 'total contractual cash obligations'
    total_row_pattern = re.compile(r"\|\s*total contractual cash obligations\s*\|([^|]+)\|([^|]+)\|")
    match = total_row_pattern.search(table.lower())
    if not match:
        print("Could not find total contractual cash obligations row", file=sys.stderr)
        sys.exit(1)

    total_str = match.group(1)
    due_within_1yr_str = match.group(2)

    total = extract_number(total_str)
    due_within_1yr = extract_number(due_within_1yr_str)

    percent = (due_within_1yr / total) * 100
    # Round to nearest whole percent as in financial disclosure
    percent_rounded = round(percent)
    answer = f"{percent_rounded}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
