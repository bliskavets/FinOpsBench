import argparse
import re

table_str = """|jurisdiction united states|jurisdiction 2007|jurisdiction -|2012|
|-|-|-|-|
|california|2007|-|2012|
|louisiana|2007|-|2012|
|mississippi|2009|-|2012|
|virginia|2006|-|2012|"""


def parse_table(table_markdown):
    """Parse the markdown table into a list of rows (each row is list of cells)."""
    rows = []
    for line in table_markdown.strip().split('\n'):
        line = line.strip()
        if not line or line.startswith('|-'):
            # skip separator row
            continue
        # Split only on '|' that are used as cell separators.
        parts = [cell.strip().lower() for cell in line.strip('|').split('|')]
        rows.append(parts)
    return rows


def get_years_of_examination(state_name, rows):
    """Given a state name and parsed table rows, compute number of years open for examination."""
    # find row with state
    for cells in rows:
        if cells[0] == state_name.lower():
            # cells expected pattern: [state, start_year, '-', end_year]
            # Extract first and last years using regex
            start_year = int(re.findall(r'\d{4}', cells[1])[0])
            end_year = int(re.findall(r'\d{4}', cells[-1])[0])
            # As seen from the sample answer logic: years_of_exam = end - start
            return end_year - start_year
    raise ValueError(f"State {state_name} not found in table")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    rows = parse_table(table_str)
    years = get_years_of_examination('mississippi', rows)

    # Write answer as string
    with open(args.output, 'w') as f:
        f.write(str(years))

if __name__ == '__main__':
    main()