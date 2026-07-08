import sys, re, argparse, math

def extract_rd_numbers(text: str):
    """Return a dict {year:int: amount(float)} for R&D expenditures mentioned in the text."""
    # Regex that captures "$ 201 million in 2017 , $ 189 million in 2016 and $ 191 million in 2015"
    pattern = re.compile(
        r"\$\s*(?P<y2017>\d+(?:\.\d+)?)\s+million\s+in\s+2017\s*,\s*\$\s*(?P<y2016>\d+(?:\.\d+)?)\s+million\s+in\s+2016\s+and\s+\$\s*(?P<y2015>\d+(?:\.\d+)?)\s+million\s+in\s+2015",
        re.IGNORECASE,
    )
    m = pattern.search(text)
    if not m:
        raise ValueError("Could not find R&D expenditure line in the provided text.")
    return {
        2015: float(m.group("y2015")),
        2016: float(m.group("y2016")),
        2017: float(m.group("y2017")),
    }


def compute_percentage_change(old_value: float, new_value: float) -> float:
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero, cannot compute percentage change.")
    return (new_value - old_value) / old_value * 100


def format_percentage(value: float, decimals: int = 1) -> str:
    # Round to the specified decimals and format with a trailing % sign.
    rounded = round(value, decimals)
    # Ensure we always show one decimal place (e.g., -1.0%)
    formatted = f"{rounded:.{decimals}f}%"
    return formatted


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in R&D expenses from 2015 to 2016.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    # The scenario description provided (truncated to the part we need for clarity).
    scenario_text = (
        "13 .\n"
        "rentals and leases the company leases sales and administrative office facilities , distribution centers , research and manufacturing facilities , as well as vehicles and other equipment under operating leases .\n"
        "total rental expense under the company 2019s operating leases was $ 239 million in 2017 and $ 221 million in both 2016 and 2015 .\n"
        "as of december 31 , 2017 , identifiable future minimum payments with non-cancelable terms in excess of one year were : ( millions ) .\n"
        "the company enters into operating leases for vehicles whose non-cancelable terms are one year or less in duration with month-to-month renewal options .\n"
        "these leases have been excluded from the table above .\n"
        "the company estimates payments under such leases will approximate $ 62 million in 2018 .\n"
        "14 .\n"
        "research and development expenditures research expenditures that relate to the development of new products and processes , including significant improvements and refinements to existing products , are expensed as incurred .\n"
        "such costs were $ 201 million in 2017 , $ 189 million in 2016 and $ 191 million in 2015 .\n"
        "the company did not participate in any material customer sponsored research during 2017 , 2016 or 2015 .\n"
    )

    rd_numbers = extract_rd_numbers(scenario_text)

    percent_change = compute_percentage_change(rd_numbers[2015], rd_numbers[2016])

    answer_str = format_percentage(percent_change, decimals=1)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()
