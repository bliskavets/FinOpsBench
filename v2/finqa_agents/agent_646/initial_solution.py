import argparse, re

SCENARIO_TEXT = """
stock performance graph comcast the graph below compares the yearly percentage change in the cumulative total shareholder return on comcast 2019s class a common stock during the five years ended december 31 , 2015 with the cumulative total returns on the standard & poor 2019s 500 stock index and with a select peer group consisting of us and other companies engaged in the cable , communications and media industries .
this peer group consists of us , as well as cablevision systems corporation ( class a ) , dish network corporation ( class a ) , directv inc .
( included through july 24 , 2015 , the date of acquisition by at&t corp. ) and time warner cable inc .
( the 201ccable subgroup 201d ) , and time warner inc. , walt disney company , viacom inc .
( class b ) , twenty-first century fox , inc .
( class a ) , and cbs corporation ( class b ) ( the 201cmedia subgroup 201d ) .
the peer group was constructed as a composite peer group in which the cable subgroup is weighted 63% ( 63 % ) and the media subgroup is weighted 37% ( 37 % ) based on the respective revenue of our cable communications and nbcuniversal segments .
the graph assumes $ 100 was invested on december 31 , 2010 in our class a common stock and in each of the following indices and assumes the reinvestment of dividends .
comparison of 5 year cumulative total return 12/1412/1312/1212/10 12/15 comcast class a s&p 500 peer group index .

----
Table:

||2011|2012|2013|2014|2015|
|-|-|-|-|-|-|
|comcast class a|$ 110|$ 177|$ 250|$ 282|$ 279|
|s&p 500 stock index|$ 102|$ 118|$ 156|$ 177|$ 180|
|peer group index|$ 110|$ 157|$ 231|$ 267|$ 265|
----

nbcuniversal nbcuniversal is a wholly owned subsidiary of nbcuniversal holdings and there is no market for its equity securities .
39 comcast 2015 annual report on form 10-k .
"""


def parse_table(text: str):
    """Parse the markdown-like table inside the scenario text.

    Returns a dict mapping row name -> {year: value_int}
    """
    # Locate the segment surrounded by lines that contain only '----'
    segments = re.split(r"^-{4,}\s*$", text, flags=re.MULTILINE)
    if len(segments) < 3:
        raise ValueError("Could not locate table in the scenario text.")
    # The table is expected to be the middle segment (segments[1])
    table_segment = segments[1]

    lines = [ln.strip() for ln in table_segment.splitlines() if ln.strip().startswith('|')]
    if not lines:
        raise ValueError("No table lines found.")

    # First data line index after header separators
    header_years = [h.strip() for h in lines[0].split('|') if h.strip()]
    years = header_years[1:]  # skip the empty cell at the beginning (row header column)

    data = {}
    for line in lines[2:]:  # skip header and separator rows
        cells = [c.strip() for c in line.split('|') if c.strip()]
        if not cells:
            continue
        row_name = cells[0].lower()  # normalize to lower case for lookup convenience
        values = {}
        for yr, val in zip(years, cells[1:]):
            # Clean the value, remove $ and commas/spaces
            clean_val = re.sub(r"[^0-9.]", "", val)
            if clean_val == "":
                continue
            # Convert to int or float
            if '.' in clean_val:
                num_val = float(clean_val)
            else:
                num_val = int(clean_val)
            values[yr] = num_val
        data[row_name] = values
    return data


def compute_difference(data: dict, year: str, row_a: str, row_b: str) -> int:
    """Return integer difference between values of two rows for the given year."""
    val_a = data[row_a.lower()][year]
    val_b = data[row_b.lower()][year]
    return int(round(val_a - val_b))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='file to write the answer')
    args = parser.parse_args()

    table_data = parse_table(SCENARIO_TEXT)
    diff = compute_difference(table_data, '2015', 'comcast class a', 's&p 500 stock index')
    answer = f"{diff}%"

    with open(args.output, 'w') as f_out:
        f_out.write(answer)


if __name__ == '__main__':
    main()