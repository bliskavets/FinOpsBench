import argparse, re, textwrap

SCENARIO_TABLE = textwrap.dedent("""
|( $ in millions ) contractual obligations|( $ in millions ) total|( $ in millions ) less than 1 year|( $ in millions ) 1-3 years|( $ in millions ) 3-5 years|after 5 years|
|-|-|-|-|-|-|
|long-term debt|$ 3531.4|$ 15.4|$ 521.6|$ 751.8|$ 2242.6|
|lease obligations|514.9|89.2|148.1|106.9|170.7|
|purchase obligations|1199.6|1078.6|104.0|16.3|0.7|
|total|$ 5245.9|$ 1183.2|$ 773.7|$ 875.0|$ 2414.0|
""")


def extract_number_from_row(row_text: str) -> float:
    """Extract the first numeric value (possibly with $ and commas) from a pipe-separated table row."""
    # find all numbers that might appear like 514.9 or $ 5245.9
    matches = re.findall(r"[-\d,.]+", row_text.replace("$", ""))
    if not matches:
        raise ValueError(f"No numeric value found in row: {row_text}")
    # the first match after the descriptive column is at index 1 (index 0 is possible part of description if numeric)
    # But safer: convert every match to float and take the first one after ensuring it's not part of the title.
    for m in matches:
        try:
            return float(m.replace(",", ""))
        except ValueError:
            pass
    raise ValueError(f"Could not convert any match to float in row: {row_text}")


def get_value(label: str) -> float:
    """Retrieve the numeric value for the provided label (row header)."""
    for line in SCENARIO_TABLE.splitlines():
        if line.strip().lower().startswith(f"|{label}".lower()):
            return extract_number_from_row(line)
    raise KeyError(f"Label '{label}' not found in table")


def calculate_percentage(lease: float, total: float) -> str:
    percentage = (lease / total) * 100.0
    # Round to nearest whole number following conventional financial reporting
    rounded = round(percentage)
    return f"{rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    lease_obligations = get_value("lease obligations")
    total_obligations = get_value("total")

    answer = calculate_percentage(lease_obligations, total_obligations)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
