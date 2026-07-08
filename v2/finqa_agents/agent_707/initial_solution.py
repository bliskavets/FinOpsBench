import argparse
import textwrap


def extract_table_block(scenario: str) -> str:
    """Extract the first markdown table that appears after a line that starts
    with the literal text ``Table:`` (case–insensitive).

    The helper is resilient to blank lines and to the presence of ``----``
    separators that may be used in the prompt to visually isolate the table
    section.
    """
    lines = scenario.splitlines()
    start_idx = None

    # 1️⃣  Locate the line that begins with "Table:" (case-insensitive).
    for i, line in enumerate(lines):
        if line.strip().lower().startswith("table:"):
            start_idx = i + 1  # the table starts *after* this line
            break

    if start_idx is None:
        raise ValueError("Could not find a line that starts with 'Table:' in the scenario")

    # 2️⃣  Skip blank lines or visual separators ("----") that may follow
    while start_idx < len(lines) and lines[start_idx].strip() in {"", "----"}:
        start_idx += 1

    # 3️⃣  Collect table lines until we hit a blank line or a separator again
    table_lines = []
    for j in range(start_idx, len(lines)):
        current = lines[j].rstrip("\n")
        if current.strip() == "" or current.strip() == "----":
            break
        table_lines.append(current)

    if not table_lines:
        raise ValueError("No markdown table content detected after 'Table:' line")

    return "\n".join(table_lines)


def parse_markdown_table(md_table: str):
    """Parse a simple GitHub-flavoured markdown table and return header + rows."""

    # Remove leading/trailing blank lines just in case
    rows_raw = [row.strip() for row in md_table.split("\n") if row.strip()]
    if len(rows_raw) < 2:
        raise ValueError("Markdown table appears malformed or empty")

    header_cells = [cell.strip() for cell in rows_raw[0].split("|") if cell.strip()]
    data_rows = []
    # Skip the header separator row (typically the 2nd row like |---|---|)
    for raw in rows_raw[2:]:
        cells = [cell.strip() for cell in raw.split("|") if cell.strip()]
        if len(cells) != len(header_cells):
            # Skip malformed rows quietly (they are irrelevant to our question)
            continue
        data_rows.append(dict(zip(header_cells, cells)))

    return header_cells, data_rows


def get_numeric(cell_value: str) -> float:
    """Convert a cell string like "$ 245" or "( 7 )" to a float."""
    # Remove $ and commas first
    cleaned = cell_value.replace("$", "").replace(",", "").strip()

    # Handle numbers wrapped in parentheses to denote negatives (e.g., "(7)")
    if cleaned.startswith("(") and cleaned.endswith(")"):
        cleaned = "-" + cleaned[1:-1]

    # Remove any residual spaces inside the string
    cleaned = cleaned.replace(" ", "")

    return float(cleaned)


def compute_minimum_rental_increase(table_rows):
    """Return the percentage increase in *minimum rental* from 2006 ➡ 2008."""
    target_row = None
    for row in table_rows:
        first_col_header = next(iter(row))  # the first header is '( in millions )'
        if "minimum rental" in row[first_col_header].lower():
            target_row = row
            break

    if target_row is None:
        raise ValueError("Row containing 'minimum rental' not found in table")

    val_2006 = get_numeric(target_row["2006"])
    val_2008 = get_numeric(target_row["2008"])

    pct_change = (val_2008 - val_2006) / val_2006 * 100
    # Round to one decimal place to match expected answer format (42.4%)
    return round(pct_change, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # The scenario description *including* the markdown table.
    # In a true evaluation setting this would be injected; here we hard-code
    # the snippet provided in the task so that the script is fully runnable.
    # ------------------------------------------------------------------
    scenario_description = textwrap.dedent(
        """
        marathon oil corporation notes to consolidated financial statements operating lease rental expense was : ( in millions ) 2008 2007 2006 minimum rental ( a ) $ 245 $ 209 $ 172 .

        ----
        Table:

        |( in millions )|2008|2007|2006|
        |-|-|-|-|
        |minimum rental ( a )|$ 245|$ 209|$ 172|
        |contingent rental|22|33|28|
        |sublease rentals|2013|2013|-7 ( 7 )|
        |net rental expense|$ 267|$ 242|$ 193|
        ----
        """
    )

    # 1️⃣  Extract & parse the markdown table
    md_table = extract_table_block(scenario_description)
    _, rows = parse_markdown_table(md_table)

    # 2️⃣  Compute the requested percentage increase
    answer_value = compute_minimum_rental_increase(rows)
    answer_str = f"{answer_value}%"  # e.g., "42.4%"

    # 3️⃣  Persist answer
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
