import argparse
import re

SCENARIO_DESCRIPTION = """
notes to consolidated financial statements 2013 ( continued ) ( amounts in millions , except per share amounts ) the estimated future benefit payments expected to be paid are presented below .
domestic pension plan foreign pension plans domestic postretirement benefit plan .

----
Table:

|years|domesticpension plan|foreignpension plans|domestic postretirementbenefit plan|
|-|-|-|-|
|2019|$ 14.5|$ 21.7|$ 3.0|
|2020|8.8|18.7|2.8|
|2021|8.0|19.8|2.6|
|2022|8.3|20.9|2.4|
|2023|7.8|21.8|2.2|
|2024 - 2028|36.7|117.2|9.8|
----

the estimated future payments for our domestic postretirement benefit plan are net of any estimated u.s .
federal subsidies expected to be received under the medicare prescription drug , improvement and modernization act of 2003 , which total no more than $ 0.3 in any individual year .
savings plans we sponsor defined contribution plans ( the 201csavings plans 201d ) that cover substantially all domestic employees .
... (omitted for brevity) ...
as of december 31 , 2018 and 2017 , the deferred compensation and deferred benefit liability balance was $ 196.2 and $ 213.2 , respectively .
amounts expensed for deferred compensation and benefit arrangements in 2018 , 2017 and 2016 were $ 10.0 , $ 18.5 and $ 18.5 , respectively .
"""


def extract_liability_amounts(text: str):
    """Extract the 2018 and 2017 deferred compensation and deferred benefit liability balances.

    Returns
    -------
    tuple
        (amount_2018, amount_2017)
    """
    # The relevant sentence contains both numbers and the keyword "liability balance".
    pattern = re.compile(
        r"liability balance was\s*\$\s*([0-9]+(?:\.[0-9]+)?)\s*and\s*\$\s*([0-9]+(?:\.[0-9]+)?)",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find liability balance amounts in the scenario description.")
    amt_2018, amt_2017 = map(float, match.groups())
    return amt_2018, amt_2017


def calculate_percentage_decrease(prev_year: float, current_year: float) -> float:
    """Calculate the percentage decrease from prev_year to current_year."""
    if prev_year == 0:
        raise ValueError("Previous year amount cannot be zero for percentage calculation.")
    return (prev_year - current_year) / prev_year * 100


def format_percentage(value: float, decimals: int = 2) -> str:
    """Format the percentage value to the desired number of decimal places followed by a percent sign."""
    return f"{value:.{decimals}f}%"


def compute_answer() -> str:
    amt_2018, amt_2017 = extract_liability_amounts(SCENARIO_DESCRIPTION)
    perc_decr = calculate_percentage_decrease(amt_2017, amt_2018)
    return format_percentage(perc_decr, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()