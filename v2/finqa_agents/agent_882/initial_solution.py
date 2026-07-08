import argparse, re, math, textwrap, sys

SCENARIO = textwrap.dedent("""
    the goldman sachs group , inc .
    and subsidiaries management 2019s discussion and analysis investing & lending investing & lending includes our investing activities and the origination of loans to provide financing to clients .
    these investments and loans are typically longer-term in nature .
    we make investments , some of which are consolidated , directly and indirectly through funds and separate accounts that we manage , in debt securities and loans , public and private equity securities , and real estate entities .
    the table below presents the operating results of our investing & lending segment. .

    ----
    Table:

    |$ in millions|year ended december 2015|year ended december 2014|year ended december 2013|
    |-|-|-|-|
    |equity securities|$ 3781|$ 4579|$ 4974|
    |debt securities and loans|1655|2246|2044|
    |total net revenues1|5436|6825|7018|
    |operating expenses|2402|2819|2686|
    |pre-tax earnings|$ 3034|$ 4006|$ 4332|
    ----
""")


def extract_value(line_name: str, year: str = "2014") -> int:
    """Extract numeric value for a given line and year from the SCENARIO text."""
    # Build a regex that captures the value in the column for the specified year.
    # We rely on the markdown table formatting.
    # Example line: |equity securities|$ 3781|$ 4579|$ 4974|
    pattern = rf"\|{line_name}\|([^|]*)\|([^|]*)\|([^|]*)\|"
    m = re.search(pattern, SCENARIO, flags=re.IGNORECASE)
    if not m:
        raise ValueError(f"Could not find line '{line_name}' in scenario text")

    # Map year to column index: 2015 -> group 1, 2014 -> group 2, 2013 -> group 3
    year_to_group = {"2015": 1, "2014": 2, "2013": 3}
    grp = year_to_group[year]
    raw_val = m.group(grp).strip()
    # Remove dollar signs, commas, spaces
    raw_val = raw_val.replace("$", "").replace(",", "").strip()
    if raw_val == "":
        raise ValueError(f"Empty value extracted for {line_name} {year}")
    return int(raw_val)


def compute_percentage(numerator: int, denominator: int) -> str:
    percentage = (numerator / denominator) * 100
    # Round to nearest whole number as in the provided correct answer (67%)
    rounded = int(round(percentage))
    return f"{rounded}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of total net revenues from equity securities for 2014.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()

    equity_2014 = extract_value("equity securities", "2014")
    total_net_rev_2014 = extract_value("total net revenues1", "2014")

    answer = compute_percentage(equity_2014, total_net_rev_2014)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()