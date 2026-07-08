import argparse
import re


def extract_benefit_payments(table_text: str) -> dict:
    """Return a mapping {year:int -> benefit_payment:float} extracted from the markdown
    like table that appears inside *table_text*.

    The function looks for patterns of the form:
        | <4-digit-year>[anything until next pipe] | <amount> |
    where <amount> may contain a leading "$", commas as thousands separators, or
    surrounding white-space.
    """

    # Regex explained quickly:
    #   \|\s*(\d{4})        – a pipe followed by optional space then a 4-digit year (capture group 1)
    #   [^|]*\|              – anything except another pipe, then the pipe that starts benefit payment col
    #   \s*\$?\s*([0-9,.]+) – optional $, number with digits / commas / dot (capture group 2)
    pattern = re.compile(r"\|\s*(\d{4})[^|]*\|\s*\$?\s*([0-9,.]+)")

    data: dict[int, float] = {}
    for match in pattern.finditer(table_text):
        year = int(match.group(1))
        amount_str = match.group(2).replace(",", "")  # strip thousands commas
        try:
            amount = float(amount_str)
        except ValueError:
            # Skip if we could not parse the number for some reason
            continue
        data[year] = amount
    return data


def percent_growth(start_val: float, end_val: float) -> float:
    """Return percentage growth rounded to two decimals."""
    if start_val == 0:
        raise ValueError("Start value for growth calculation is zero – cannot divide by zero.")
    return round((end_val - start_val) / start_val * 100.0, 2)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output answer file")
    args = parser.parse_args()

    # The table copied verbatim from the scenario. Note: indentation is irrelevant; we parse with regex.
    table_text = """
    | |benefit payments|expected subsidy receipts|net benefit payments|
    |-| -|-|-|
    |2010|$ 2714|$ 71|$ 2643|
    |2011|3028|91|2937|
    |2012|3369|111|3258|
    |2013|3660|134|3526|
    |2014|4019|151|3868|
    |2015 2013 2019|22686|1071|21615|
    """

    payments = extract_benefit_payments(table_text)
    # We specifically need 2011 → 2012 growth
    growth_11_12 = percent_growth(payments[2011], payments[2012])

    answer = f"{growth_11_12}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
