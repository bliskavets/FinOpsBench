import argparse
import re

# Step 1: embed the scenario description and table exactly as provided.
SCENARIO = """
for purposes of determining entergy corporation's relative performance for the 2006-2008 period , the committee used the philadelphia utility index as the peer group .
based on market data and the recommendation of management , the committee compared entergy corporation's total shareholder return against the total shareholder return of the companies that comprised the philadelphia utility index .
based on a comparison of entergy corporation's performance relative to the philadelphia utility index as described above , the committee concluded that entergy corporation had exceeded the performance targets for the 2006-2008 performance cycle with entergy finishing in the first quartile which resulted in a payment of 250% ( 250 % ) of target ( the maximum amount payable ) .
each performance unit was then automatically converted into cash at the rate of $ 83.13 per unit , the closing price of entergy corporation common stock on the last trading day of the performance cycle ( december 31 , 2008 ) , plus dividend equivalents accrued over the three-year performance cycle .
see the 2008 option exercises and stock vested table for the amount paid to each of the named executive officers for the 2006-2008 performance unit cycle .
stock options the personnel committee and in the case of the named executive officers ( other than mr .
leonard , mr .
denault and mr .
smith ) , entergy's chief executive officer and the named executive officer's supervisor consider several factors in determining the amount of stock options it will grant under entergy's equity ownership plans to the named executive officers , including : individual performance ; prevailing market practice in stock option grants ; the targeted long-term value created by the use of stock options ; the number of participants eligible for stock options , and the resulting "burn rate" ( i.e. , the number of stock options authorized divided by the total number of shares outstanding ) to assess the potential dilutive effect ; and the committee's assessment of other elements of compensation provided to the named executive officer for stock option awards to the named executive officers ( other than mr .
leonard ) , the committee's assessment of individual performance of each named executive officer done in consultation with entergy corporation's chief executive officer is the most important factor in determining the number of options awarded .
THE FOLLOWING TABLE SETS FORTH THE NUMBER OF STOCK OPTIONS GRANTED TO EACH NAMED EXECUTIVE OFFICER IN 2008 .
THE EXERCISE PRICE FOR EACH OPTION WAS $ 108.20 , WHICH WAS THE CLOSING FAIR MARKET VALUE OF ENTERGY CORPORATION COMMON STOCK ON THE DATE OF GRANT. .

----
Table:

|named exeutive officer|stock options|
|-|-|
|j . wayne leonard|175000|
|leo p . denault|50000|
|richard j . smith|35000|
|e . renae conley|15600|
|hugh t . mcdonald|7000|
|haley fisackerly|5000|
|joseph f . domino|7000|
|roderick k . west|8000|
|theodore h . bunting jr .|18000|
|carolyn shanks|7000|
----

THE OPTION GRANTS AWARDED TO THE NAMED EXECUTIVE OFFICERS ( OTHER THAN MR .
leonard and mr .
lewis ) RANGED IN AMOUNT BETWEEN 5000 AND 50000 SHARES .
mr .
lewis did not receive any stock option awards in 2008 .
in THE CASE OF MR .
leonard , WHO RECEIVED 175000 STOCK OPTIONS , THE COMMITTEE TOOK SPECIAL NOTE OF HIS PERFORMANCE AS ENTERGY CORPORATION'S CHIEF EXECUTIVE OFFICER .
AMONG OTHER THINGS , THE COMMITTEE NOTED THAT .
"""

# We keep the table separate for easier parsing (it is also inside the scenario but reproduced here for clarity).
TABLE = """|named exeutive officer|stock options|\n|-|-|\n|j . wayne leonard|175000|\n|leo p . denault|50000|\n|richard j . smith|35000|\n|e . renae conley|15600|\n|hugh t . mcdonald|7000|\n|haley fisackerly|5000|\n|joseph f . domino|7000|\n|roderick k . west|8000|\n|theodore h . bunting jr .|18000|\n|carolyn shanks|7000|"""

TARGET_OFFICER = "leo p . denault"


def extract_exercise_price(text: str) -> float:
    """Extract the exercise price expressed as a dollar amount from the scenario string."""
    # Look for a dollar amount following the phrase "exercise price".
    # Regex will capture something like "$ 108.20" or "$108.20".
    pattern = re.compile(r"exercise price[^$]*\$\s*([0-9]{1,3}(?:\,[0-9]{3})*(?:\.[0-9]{1,2})?)", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Exercise price not found in scenario description.")
    price_str = match.group(1).replace(",", "")
    return float(price_str)


def parse_table(table_str: str) -> dict:
    """Parse the Markdown-like table into a mapping from officer name to option count."""
    lines = [line.strip() for line in table_str.strip().split("\n") if line.strip()]
    # Skip header (first line) and separator (second line)
    data_lines = lines[2:]
    mapping = {}
    for line in data_lines:
        # Each line is like |name|number|
        cols = [c.strip() for c in line.split("|") if c.strip()]
        if len(cols) != 2:
            continue
        name, number_str = cols
        try:
            number = int(number_str.replace(",", ""))
        except ValueError:
            continue
        mapping[name.lower()] = number
    return mapping


def compute_total_value(options: int, price: float) -> float:
    """Return the total value in millions rounded to one decimal place."""
    total = options * price  # absolute dollars
    millions = total / 1_000_000
    # Round to one decimal as in the expected answer (5.4)
    return round(millions, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    price = extract_exercise_price(SCENARIO)
    table_mapping = parse_table(TABLE)

    # Retrieve option count for Leo P. Denault
    options = table_mapping.get(TARGET_OFFICER)
    if options is None:
        raise ValueError(f"Officer {TARGET_OFFICER} not found in table.")

    answer_value = compute_total_value(options, price)

    # Produce answer as string without units, matching expected format (e.g., "5.4")
    answer_str = str(answer_value)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
