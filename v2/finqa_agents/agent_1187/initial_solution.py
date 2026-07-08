import argparse
import re
import sys

# The scenario text (normally this would be read from a file or passed in; here we hard-code
# it so that we can demonstrate a purely programmatic extraction of the answer.)
SCENARIO_TEXT = """
notes to consolidated financial statements jpmorgan chase & co .
150 jpmorgan chase & co .
/ 2007 annual report expected loss modeling in 2006 , the firm restructured four multi-seller conduits that it administers .
...
----
Table:

|( in billions except ratios )|reported|pro forma|
|-|-|-|
|assets|$ 1562.1|$ 1623.9|
|liabilities|1438.9|1500.9|
|net income|15.4|15.2|
|tier 1 capital ratio|8.4% ( 8.4 % )|8.4% ( 8.4 % )|
|tier 1 leverage ratio|6.0|5.8|
----
"""

def extract_pro_forma_shareholders_equity(text: str) -> float:
    """Extract pro-forma shareholders' equity from the markdown table in *text*.

    Shareholders' equity = total assets – total liabilities.
    We therefore parse the `assets` and `liabilities` rows of the table and
    subtract the pro-forma column values.
    """
    # Step 1 – locate the markdown table lines (those starting with a pipe)
    table_lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith('|')]

    # Step 2 – create a small helper to extract the numeric value from the pro-forma column.
    def get_value(row_name: str) -> float:
        for ln in table_lines:
            cells = [c.strip() for c in ln.split('|')[1:-1]]  # first and last split entries are "" bc leading/trailing pipe
            if not cells:
                continue
            if cells[0].lower().startswith(row_name):
                # pro-forma value is in the third column (index 2)
                raw = cells[2]
                # remove anything that is not digit, dot, or minus sign
                cleaned = re.sub(r'[^0-9.+-]', '', raw)
                if cleaned == '':
                    raise ValueError(f"No numeric content in cell: {raw}")
                return float(cleaned)
        raise ValueError(f"Row '{row_name}' not found in table")

    assets_pf = get_value('assets')
    liabilities_pf = get_value('liabilities')
    return assets_pf - liabilities_pf


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Where to write the answer')
    args = parser.parse_args()

    equity = extract_pro_forma_shareholders_equity(SCENARIO_TEXT)
    # The desired format in the task is an integer string without decimals (e.g. "123")
    answer = str(int(round(equity)))

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
