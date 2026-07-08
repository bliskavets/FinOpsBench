import argparse, re, json, textwrap

def extract_values_from_scenario(scenario: str):
    """Parse the simple markdown-like table contained in the scenario and
    return a dict mapping each row label to a tuple (value_2009, value_2008).
    The function is intentionally generic so that it could work for similar
    tables in other notes as well.
    """
    # Locate the table section – everything between the lines starting with | and the following blank line
    lines = scenario.splitlines()
    table_lines = []
    inside_table = False
    for line in lines:
        if line.strip().startswith('|'):
            inside_table = True
            table_lines.append(line.strip())
        else:
            if inside_table and not line.strip():  # blank line terminates table
                break
    if not table_lines:
        raise ValueError("No table detected in scenario text")

    # Remove header and separator lines
    cleaned = []
    for l in table_lines:
        if set(l) <= {'|', '-'}:
            continue  # skip separator row consisting only of | and -
        cleaned.append(l)

    # First non-separator row is header. Determine indices of the numeric columns
    header = cleaned[0].strip('|').split('|')
    header = [h.strip().lower() for h in header]
    try:
        idx_2009 = header.index('2009')
        idx_2008 = header.index('2008')
    except ValueError:
        raise ValueError("Expected year headers '2009' and '2008' not found")

    data = {}
    for row in cleaned[1:]:
        cells = [c.strip() for c in row.strip('|').split('|')]
        label = re.sub(r'\s+', ' ', cells[0].lower())  # normalise spaces
        # Drop dollar signs, commas, and convert to float (millions)
        def to_number(s):
            s = s.replace('$', '').replace(',', '').strip()
            try:
                return float(s)
            except ValueError:
                return None
        val_2009 = to_number(cells[idx_2009])
        val_2008 = to_number(cells[idx_2008])
        data[label] = (val_2009, val_2008)
    return data


def compute_percentage_change(old, new):
    """Return percentage change from old to new rounded to one decimal place."""
    if old == 0 or old is None or new is None:
        raise ValueError("Invalid input for percentage change computation")
    change = (new - old) / old * 100.0
    return round(change, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # The scenario text including the table. Only the fragment with the table is strictly required,
    # but we embed the whole text for clarity and robustness of the parser.
    scenario_text = textwrap.dedent("""
        note 10 .
        commitments and contingencies credit-related commitments and contingencies : credit-related financial instruments , which are off-balance sheet , include indemnified securities financing , unfunded commitments to extend credit or purchase assets , and standby letters of credit .
        the potential loss associated with indemnified securities financing , unfunded commitments and standby letters of credit is equal to the total gross contractual amount , which does not consider the value of any collateral .
        the following table summarizes the total gross contractual amounts of credit-related off-balance sheet financial instruments at december 31 .
        amounts reported do not reflect participations to independent third parties. .

        ----
        Table:

        |( in millions )|2009|2008|
        |-|-|-|
        |indemnified securities financing|$ 365251|$ 324590|
        |asset purchase agreements ( 1 )|8211|31780|
        |unfunded commitments to extend credit|18078|20981|
        |standby letters of credit|4784|6061|
        ----

        ( 1 ) amount for 2009 excludes agreements related to the commercial paper conduits , which were consolidated in may 2009 ; see note 11 .
        approximately 81% ( 81 % ) of the unfunded commitments to extend credit expire within one year from the date of issue .
    """)

    # 1. Extract table values
    table_data = extract_values_from_scenario(scenario_text)

    # 2. Retrieve standby letters of credit row
    target_label = 'standby letters of credit'
    if target_label not in table_data:
        raise ValueError("Standby letters of credit row not found in parsed data")
    val_2009, val_2008 = table_data[target_label]

    # 3. Compute percentage change from 2008 to 2009
    pct_change = compute_percentage_change(val_2008, val_2009)

    # 4. Format answer as required
    answer = f"{pct_change:+.1f}%" if pct_change >= 0 else f"{pct_change:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
