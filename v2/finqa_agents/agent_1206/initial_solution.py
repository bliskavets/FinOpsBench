import argparse
import re


def clean_cell(cell: str) -> str:
    """Return cell stripped and lowercase."""
    return cell.strip().lower()


def extract_int(value_str: str) -> int:
    """Given a messy cell value like "$ -50 ( 50 )" return its **first** signed integer.
    The data pattern is always something like:
        "$ -50 ( 50 )"   -> -50
        "29"              -> 29
        "-9 ( 9 )"        -> -9
    We therefore look for the first signed/unsigned integer in the string.
    """
    # Remove $ and commas for robustness, then search for signed int
    value_str = value_str.replace("$", "").replace(",", "")
    match = re.search(r"[-+]?\d+", value_str)
    if not match:
        raise ValueError(f"Could not parse numeric value from cell: {value_str}")
    return int(match.group(0))


def parse_markdown_table(table_str: str):
    """Parse a GitHub-flavoured markdown table into a mapping
    (company, year) -> integer value.
    The table may contain a leading / trailing pipe on each line; we handle both cases.
    Separator rows made solely of dashes are ignored.
    """

    data = {}
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]

    # Remove separator row consisting primarily of dashes and pipes
    content_lines = [ln for ln in lines if not re.fullmatch(r"\|?-+\|?-+", ln.replace(" ", ""))]

    # The first non-separator line is the header
    header_line = content_lines[0]
    header_parts = [clean_cell(p) for p in header_line.strip("| ").split("|")]

    # Example header_parts: ["years ended december 31,", "2016", "2015", "2014"]
    years = [p for p in header_parts[1:]]  # "2016", "2015", "2014"

    # Process the remaining rows
    for row_line in content_lines[1:]:
        # Skip any further separator rows, just in case
        if set(row_line.replace("|", "").replace(" ", "")) <= {"-"}:
            continue

        parts = [clean_cell(p) for p in row_line.strip("| ").split("|")]
        # If parts length can be less than expected due to trailing empty cell, pad it
        if len(parts) < len(years) + 1:
            parts += [""] * (len(years) + 1 - len(parts))

        company = parts[0]
        for idx, year in enumerate(years, start=1):
            cell_val = parts[idx]
            if not cell_val:
                continue  # skip blanks
            data[(company, year)] = extract_int(cell_val)

    return data


def compute_change(data: dict, company: str, year_from: int, year_to: int) -> int:
    """Return difference value(year_to) - value(year_from)."""
    company = company.lower()
    return data[(company, str(year_to))] - data[(company, str(year_from))]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    table_str = """
    |years ended december 31,|2016|2015|2014|
    |-|-|-|-|
    |aes corporation|$ -50 ( 50 )|$ -31 ( 31 )|$ -34 ( 34 )|
    |chile|-9 ( 9 )|-18 ( 18 )|-30 ( 30 )|
    |colombia|-8 ( 8 )|29|17|
    |mexico|-8 ( 8 )|-6 ( 6 )|-14 ( 14 )|
    |philippines|12|8|11|
    |united kingdom|13|11|12|
    |argentina|37|124|66|
    |other|-2 ( 2 )|-10 ( 10 )|-17 ( 17 )|
    |total ( 1 )|$ -15 ( 15 )|$ 107|$ 11|
    """

    data = parse_markdown_table(table_str)
    change = compute_change(data, "aes corporation", 2014, 2015)

    with open(args.output, "w") as f:
        f.write(str(change))


if __name__ == "__main__":
    main()
