import argparse
import re

# The scenario description and table. In a real setting this could be read from
# a file or another data source.  Here we embed the exact text that was supplied
# in the prompt so that we can programmatically extract the two fair-value
# numbers that are needed to answer the question.
SCENARIO_TABLE = """
||2013|2012|2011|
|-|-|-|-|
|average risk-free interest rate|0.8% ( 0.8 % )|0.7% ( 0.7 % )|1.7% ( 1.7 % )|
|expected dividend yield|none|none|none|
|expected volatility|31% ( 31 % )|31% ( 31 % )|27% ( 27 % )|
|expected life ( years )|4.6|4.6|4.5|
|fair value per share|$ 19.47|$ 23.93|$ 22.78|
"""


def extract_fair_values(table_markdown: str) -> dict:
    """Parse the mini-markdown table and return a mapping year->fair value.

    The row we need begins with the string 'fair value per share'.  We use a
    simple regular-expression based parser that finds that particular row and
    then extracts the dollar amounts that follow it.  The function returns a
    dictionary like {"2013": 19.47, "2012": 23.93, "2011": 22.78}.
    """
    lines = [ln.strip() for ln in table_markdown.splitlines() if ln.strip()]
    fair_row = None
    for ln in lines:
        if ln.lower().startswith("|fair value per share"):
            fair_row = ln
            break
    if fair_row is None:
        raise ValueError("Could not find the 'fair value per share' row in the table")

    # The line is a pipe-separated markdown row.  Split by '|' and ignore the
    # first empty element (because the line starts with a pipe)
    parts = [p.strip() for p in fair_row.split('|')][1:]
    # parts[0] is the row title, subsequent parts are 2013, 2012, 2011 …
    title = parts[0]
    if not title.lower().startswith('fair value per share'):
        raise ValueError('Unexpected row encountered while parsing fair values')

    values = parts[1:]  # should be [2013_value, 2012_value, 2011_value]
    years = ['2013', '2012', '2011']
    result = {}
    dollar_re = re.compile(r"\$\s*([0-9]+(?:\.[0-9]+)?)")
    for yr, cell in zip(years, values):
        m = dollar_re.search(cell)
        if not m:
            raise ValueError(f"Could not extract dollar value for year {yr}")
        result[yr] = float(m.group(1))
    return result


def calculate_percentage_change(old: float, new: float) -> int:
    """Return the rounded percentage change from *old* to *new*.

    The computation is ((new - old) / old) * 100, rounded to the nearest whole
    number (using Python's built-in round, which rounds half to even, but that
    is sufficient for this purpose).
    """
    raw_change = (new - old) / old * 100
    return round(raw_change)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    fair_values = extract_fair_values(SCENARIO_TABLE)
    value_2012 = fair_values["2012"]
    value_2013 = fair_values["2013"]

    pct_change = calculate_percentage_change(value_2012, value_2013)
    answer = f"{pct_change}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
