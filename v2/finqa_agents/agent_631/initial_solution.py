import argparse, re, sys, textwrap, json

def extract_value(table_text: str, label: str):
    # regex to capture value after the label followed by | then maybe $ and number possibly with commas and parentheses
    pattern = rf"\|{re.escape(label)}\|([^|]+)\|"
    match = re.search(pattern, table_text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Label '{label}' not found in the provided table text.")
    raw_val = match.group(1).strip()
    # remove dollar sign, commas, spaces, parentheses
    raw_val = raw_val.replace("$", "").replace(",", "").strip()
    # handle negative in parentheses e.g. ( 3000 )
    if raw_val.startswith('(') and raw_val.endswith(')'):
        raw_val = '-' + raw_val[1:-1].strip()
    try:
        return float(raw_val)
    except ValueError as e:
        raise ValueError(f"Unable to parse numeric value for label '{label}': '{raw_val}'.") from e

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # Embed the scenario table as a raw multiline string so we can parse it.
    table_text = textwrap.dedent("""
    |net tangible assets acquired as of may 2 2006|$ 24800|
    |-|-|
    |in-process research and development|600|
    |developed technology and know how|1900|
    |customer relationship|800|
    |trade name|400|
    |deferred income taxes|-3000 ( 3000 )|
    |goodwill|5800|
    |estimated purchase price|$ 31300|
    """)

    goodwill = extract_value(table_text, "goodwill")
    purchase_price = extract_value(table_text, "estimated purchase price")

    percentage = (goodwill / purchase_price) * 100
    # Round to one decimal place as in the expected answer
    answer = f"{percentage:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()