import argparse, re, math

def extract_table_values(text):
    """Return a dict year->value (int) extracted from markdown table rows like |2008|$ 193101|"""
    values = {}
    # look for rows that start with a bar, capture year and number
    row_pattern = re.compile(r"\|(\d{4})\|[^\d\-]*([\d,]+)")
    for year, num in row_pattern.findall(text):
        # remove commas that might appear in large numbers
        clean_num = int(num.replace(',', ''))
        values[int(year)] = clean_num
    return values

SCENARIO = """
ventas , inc .
notes to consolidated financial statements 2014 ( continued ) applicable indenture .
... (long scenario text omitted for brevity in code) ...
----
Table:

|2008|$ 193101|
|-|-|
|2009|605762|
|2010|282138|
|2011|303191|
|2012|527221|
|thereafter|1436263|
|total maturities|3347676|
|unamortized fair value adjustment|19669|
|unamortized commission fees and discounts|-6846 ( 6846 )|
|senior notes payable and other debt|$ 3360499|
----
."""


def compute_growth_rate(values, start_year, end_year):
    if start_year not in values or end_year not in values:
        raise ValueError("Required years not present in table")
    start_val = values[start_year]
    end_val = values[end_year]
    growth = (end_val - start_val) / start_val * 100
    # round to nearest whole percent
    return f"{round(growth)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    values = extract_table_values(SCENARIO)
    answer = compute_growth_rate(values, 2008, 2009)

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()