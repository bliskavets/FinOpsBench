import argparse
import re

# Scenario description including the table. In a real setting this could be read
# from a file, an API, etc., but for the purpose of the initial solution we keep
# it embedded so that the logic that extracts the answer can be demonstrated.
SCENARIO = """
on may 12 , 2017 , the company 2019s stockholders approved the american water works company , inc .
2017 omnibus equity compensation plan ( the 201c2017 omnibus plan 201d ) .
a total of 7.2 million shares of common stock may be issued under the 2017 omnibus plan .
as of december 31 , 2017 , 7.2 million shares were available for grant under the 2017 omnibus plan .
...
----
Table:

||2017|2016|2015|
|-|-|-|-|
|stock options|$ 1|$ 2|$ 2|
|rsus|9|8|8|
|nonqualified employee stock purchase plan|1|1|1|
|stock-based compensation|11|11|11|
|income tax benefit|-4 ( 4 )|-4 ( 4 )|-4 ( 4 )|
|stock-based compensation expense net of tax|$ 7|$ 7|$ 7|
----
"""


def extract_row_values(table_text: str, row_name: str):
    """Return a list of the three numeric values (2017, 2016, 2015) for the
    given row name by parsing the markdown-like table contained in
    `table_text`. We keep the parser simple and robust to stray characters such
    as "$", commas, spaces or surrounding parenthesis.
    """
    # Build a pattern that finds the row that starts with |<row_name>| and then
    # captures the three cell values up to the next '|'.
    pattern = rf"\|{re.escape(row_name)}\|([^|]*)\|([^|]*)\|([^|]*)\|"
    m = re.search(pattern, table_text, re.IGNORECASE)
    if not m:
        raise ValueError(f"Row '{row_name}' not found in the table.")

    raw_values = [m.group(i).strip() for i in range(1, 4)]

    cleaned_values = []
    for raw in raw_values:
        # Remove dollar signs, spaces, commas and parentheses.
        cleaned = re.sub(r"[\$,()\s]", "", raw)
        # At this point strings like "-4" or "11" remain. Convert to int.
        try:
            cleaned_values.append(int(cleaned))
        except ValueError:
            # If something unexpected is encountered we raise an explicit error
            # so that debugging is easier.
            raise ValueError(f"Unable to convert '{raw}' to integer after cleaning -> '{cleaned}'")
    return cleaned_values  # [val_2017, val_2016, val_2015]


def compute_tax_rate():
    """Compute the effective tax rate on stock-based compensation for each of
    the three years and confirm they are identical. The tax rate is defined as
    |income tax benefit| divided by stock-based compensation expense.
    """
    stock_comp = extract_row_values(SCENARIO, "stock-based compensation")
    tax_benefit = extract_row_values(SCENARIO, "income tax benefit")

    rates = []
    for comp, tax in zip(stock_comp, tax_benefit):
        if comp == 0:
            raise ZeroDivisionError("Stock-based compensation expense is zero – cannot compute rate.")
        # Tax benefit is recorded as negative – we take the absolute value.
        rate = abs(tax) / comp
        rates.append(rate)

    # Sanity check: all three years should show (almost) the same rate.
    if not all(abs(r - rates[0]) < 1e-6 for r in rates[1:]):
        raise ValueError("Computed tax rates differ across years – scenario assumption violated.")

    # Convert to percentage with one decimal place as requested in the answer.
    percentage = round(rates[0] * 100, 1)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the effective tax rate on stock-based compensation.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    answer = compute_tax_rate()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
