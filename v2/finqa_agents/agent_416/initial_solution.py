import argparse
import re

def parse_table(text):
    """Parses the markdown looking table and returns a dict of year/label -> integer value (in thousands)."""
    lines = []
    in_table = False
    for line in text.splitlines():
        if line.strip().startswith("|") and line.strip().endswith("|"):
            # ignore the header separator (| - | - | etc.)
            if set(line.strip()) <= {"|", "-", " "}:
                continue
            lines.append(line.strip())
    data = {}
    for l in lines:
        # split into cells by '|', ignore the first and last empty due to leading/ending |
        cells = [c.strip() for c in l.split("|")[1:-1]]
        if len(cells) != 2:
            continue
        key, value = cells
        # Remove $ and commas and spaces from value
        value_clean = re.sub(r"[^0-9.]", "", value)
        if value_clean == "":
            continue
        try:
            data[key.lower()] = int(float(value_clean))
        except ValueError:
            pass
    return data


def compute_next_24_month_payments(data):
    """Return sum of 2008 and 2009 payments, if present, as int."""
    total = 0
    for year in ("2008", "2009"):
        if year.lower() in data:
            total += data[year.lower()]
        else:
            raise KeyError(f"Year {year} not found in data table.")
    return total


def main(output_path):
    scenario = """
american tower corporation and subsidiaries notes to consolidated financial statements 2014 ( continued ) maturities 2014as of december 31 , 2007 , aggregate carrying value of long-term debt , including capital leases , for the next five years and thereafter are estimated to be ( in thousands ) : year ending december 31 .

----
Table:

|2008|$ 1817|
|-|-|
|2009|1241|
|2010|78828|
|2011|13714|
|2012|1894998|
|thereafter|2292895|
|total cash obligations|$ 4283493|
|accreted value of the discount and premium of 3.00% ( 3.00 % ) notes and 7.125% ( 7.125 % ) notes|1791|
|balance as of december 31 2007|$ 4285284|
----
"""
    data = parse_table(scenario)
    answer = compute_next_24_month_payments(data)
    # We expect answer in thousands, it's already given in thousands per scenario.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)
