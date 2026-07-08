import argparse
import re
import textwrap

def clean_value(value_str: str) -> int:
    """Convert a string dollar/number amount (possibly like "-25 ( 25 )") to an int.
    The figures in the disclosure are stated in *millions*, so we return an int
    representing the value in millions.
    """
    # Remove dollar sign and commas
    v = value_str.replace("$", "").replace(",", "").strip()

    # Values such as "-25 ( 25 )" contain two numbers (accounting convention to
    # show the absolute amount in parenthesis).  We only need the first number.
    # Split on whitespace or parens and take the first numeric token.
    tokens = re.split(r"[()\s]+", v)
    for tok in tokens:
        if tok == "" or tok == "-":
            continue
        if re.fullmatch(r"-?\d+(?:\.\d+)?", tok):
            return int(float(tok))

    raise ValueError(f"Could not parse numeric value from '{value_str}'")


def extract_row_value(table_lines, row_name: str, year_column_index: int) -> int:
    """Extract the integer amount (in millions) for a specific row and year.

    Args:
        table_lines: list of raw table lines (pipe‐delimited) **including** the
            header row.
        row_name: the textual name of the row, e.g. "beginning balance".
        year_column_index: 0 for 2016, 1 for 2015, etc. (relative to header).
    Returns:
        Integer amount for that cell (in millions).
    """
    target_prefix = f"|{row_name.lower()}"

    for ln in table_lines:
        # Remove leading indentation but keep the pipe at position 0
        stripped_lead = ln.lstrip()
        if stripped_lead.lower().startswith(target_prefix):
            # Split on '|' *after* stripping the trailing newline
            parts = [p.strip() for p in stripped_lead.strip().split("|") if p.strip() != ""]
            # parts[0] is the descriptive label; the remaining parts correspond to years
            raw_val = parts[1 + year_column_index]
            return clean_value(raw_val)

    raise ValueError(f"Row '{row_name}' not found in table")


def compute_net_change(scenario_text: str, year: int = 2016) -> int:
    """Compute net change (ending − beginning) for Allowance for Doubtful Accounts.

    Args:
        scenario_text: full disclosure text that includes the Markdown table.
        year: fiscal year of interest (default 2016).
    Returns:
        Ending balance minus beginning balance (in millions, may be negative).
    """
    lines = scenario_text.split("\n")

    # -----------------------------------------------------------
    # 1️⃣  Isolate the markdown table between the '----' markers
    # -----------------------------------------------------------
    inside_table = False
    table_lines = []
    for ln in lines:
        if ln.strip().startswith("----"):
            # Toggle capture state
            if not inside_table:
                inside_table = True
                continue  # skip the delimiter line itself
            else:
                break  # reached the closing delimiter
        if inside_table:
            if ln.strip() == "":
                continue  # skip blank lines inside table block
            table_lines.append(ln)

    if not table_lines:
        raise ValueError("Table block not found in scenario text")

    # -----------------------------------------------------------
    # 2️⃣  Determine which column corresponds to the requested year
    # -----------------------------------------------------------
    header_line = None
    for ln in table_lines:
        if "( millions )" in ln:
            header_line = ln
            break

    if header_line is None:
        raise ValueError("Header row not located in table")

    header_parts = [p.strip() for p in header_line.strip().split("|") if p.strip() != ""]
    # Expected: ['( millions )', '2016', '2015', '2014']
    if str(year) not in header_parts:
        raise ValueError(f"Year {year} not present in header {header_parts}")

    year_idx = header_parts.index(str(year)) - 1  # subtract 1 for the description column

    # -----------------------------------------------------------
    # 3️⃣  Fetch beginning and ending balances, then compute delta
    # -----------------------------------------------------------
    beginning = extract_row_value(table_lines, "beginning balance", year_idx)
    ending = extract_row_value(table_lines, "ending balance", year_idx)

    return ending - beginning


def main():
    parser = argparse.ArgumentParser(description="Compute the net change in allowance for doubtful accounts for 2016")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # The scenario text (including the markdown table).  In an actual pipeline
    # this would be provided to the agent; for Step 1 we embed it directly.
    scenario_text = textwrap.dedent("""
        cash and cash equivalents cash equivalents include highly-liquid investments with a maturity of three months or less when purchased .
        accounts receivable and allowance for doubtful accounts accounts receivable are carried at the invoiced amounts , less an allowance for doubtful accounts , and generally do not bear interest .
        the company estimates the balance of allowance for doubtful accounts by analyzing accounts receivable balances by age and applying historical write-off and collection trend rates .
        the company 2019s estimates include separately providing for customer receivables based on specific circumstances and credit conditions , and when it is deemed probable that the balance is uncollectible .
        account balances are charged off against the allowance when it is determined the receivable will not be recovered .
        the company 2019s allowance for doubtful accounts balance also includes an allowance for the expected return of products shipped and credits related to pricing or quantities shipped of $ 14 million , $ 15 million and $ 14 million as of december 31 , 2016 , 2015 , and 2014 , respectively .
        returns and credit activity is recorded directly to sales as a reduction .
        the following table summarizes the activity in the allowance for doubtful accounts: .

        ----
        Table:

        |( millions )|2016|2015|2014|
        |-|-|-|-|
        |beginning balance|$ 75|$ 77|$ 81|
        |bad debt expense|20|26|23|
        |write-offs|-25 ( 25 )|-22 ( 22 )|-20 ( 20 )|
        |other ( a )|-2 ( 2 )|-6 ( 6 )|-7 ( 7 )|
        |ending balance|$ 68|$ 75|$ 77|
        ----
    """)

    net_change = compute_net_change(scenario_text, year=2016)

    # The desired output is the integer as a string (e.g., "-7")
    with open(args.output, "w") as fh:
        fh.write(str(net_change))


if __name__ == "__main__":
    main()
