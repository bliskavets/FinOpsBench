import argparse, re, json, sys, textwrap

def extract_table_rows(table_text: str):
    """Return list of rows where each row is list of cell strings."""
    rows = []
    for line in table_text.strip().splitlines():
        line = line.strip()
        # We only need lines that start with a pipe character (markdown table)
        if not line.startswith("|"):
            continue
        # remove leading and trailing pipe then split by pipe
        cells = [c.strip() for c in line.strip("|").split("|")]
        rows.append(cells)
    return rows


def parse_numeric(value: str):
    """Return integer if value represents a number, else None."""
    value = value.replace(",", "")  # remove thousands separator if any
    m = re.match(r"^(-?\d+)$", value)
    if m:
        return int(m.group(1))
    return None


def main(output_path: str):
    # The scenario table as provided in the prompt (markdown style)
    table_markdown = textwrap.dedent(
        """
        |( in thousands )|net undeveloped acres expiring year ended december 31 , 2015|net undeveloped acres expiring year ended december 31 , 2016|net undeveloped acres expiring year ended december 31 , 2017|
        |-|-|-|-|
        |u.s .|211|150|94|
        |e.g .|36|2014|2014|
        |other africa|1950|1502|1089|
        |total africa|1986|1502|1089|
        |other international|88|2014|2014|
        |total|2285|1652|1183|
        """
    )

    rows = extract_table_rows(table_markdown)
    if not rows or len(rows) < 3:
        raise ValueError("Failed to parse markdown rows")

    header = rows[0]  # first row is header
    # Index of the 2015 column
    try:
        col_2015_idx = header.index(
            "net undeveloped acres expiring year ended december 31 , 2015")
    except ValueError:
        # Fallback: assume second column
        col_2015_idx = 1

    target_regions = {"other africa", "total africa"}
    total = 0
    for row in rows[2:]:  # skip header and separator
        if not row:
            continue
        region = row[0].lower().strip()
        if region in target_regions:
            value_str = row[col_2015_idx]
            num = parse_numeric(value_str)
            if num is None:
                raise ValueError(f"Expected numeric value for region {region} but got '{value_str}'")
            total += num

    # The question explicitly asks for the value "in thousands"; the table values are already stated "( in thousands )".
    answer = str(total)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output answer file")
    args = parser.parse_args()
    main(args.output)
