import argparse, re, sys, textwrap

def extract_values_from_table(scenario_text):
    """Extract 2014 and 2013 values for average total short-duration advances."""
    # Find the markdown table row that starts with "average total short-duration advances"
    pattern_row = re.compile(r"\|\s*average total short-duration advances\s*\|([^\n]+)")
    m_row = pattern_row.search(scenario_text.lower())
    if not m_row:
        raise ValueError("Required row not found in scenario text")

    # The rest of the row contains cell values separated by '|'
    row_rest = m_row.group(1)
    cells = [c.strip() for c in row_rest.split('|')]
    # Expect at least 2 cells: 2014 and 2013
    if len(cells) < 2:
        raise ValueError("Unexpected table format")

    def cell_to_number(cell):
        # Remove $ commas and spaces
        num_str = re.sub(r"[^0-9.]+", "", cell)
        return float(num_str)

    value_2014 = cell_to_number(cells[0])
    value_2013 = cell_to_number(cells[1])
    return value_2014, value_2013


def calculate_percentage_change(v_new, v_old):
    return (v_new - v_old) / v_old * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Scenario text as provided (trimmed for clarity but must include the table row we need)
    scenario_text = textwrap.dedent("""
    |( in millions )|2014|2013|2012|
    |-|-|-|-|
    |average u.s . short-duration advances|$ 2355|$ 2356|$ 1972|
    |average non-u.s . short-duration advances|1512|1393|1393|
    |average total short-duration advances|$ 3867|$ 3749|$ 3365|
    |average short-durance advances to average loans and leases|24% ( 24 % )|27% ( 27 % )|29% ( 29 % )|
    """)

    v2014, v2013 = extract_values_from_table(scenario_text)
    pct_change = calculate_percentage_change(v2014, v2013)
    # Round to one decimal place as in expected answer
    answer = f"{round(pct_change, 1)}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()
