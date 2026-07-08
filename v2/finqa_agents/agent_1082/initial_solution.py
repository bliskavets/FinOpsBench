import argparse, re, json, sys, textwrap

def extract_net_revenues(text):
    """Parse net revenue figures for 2009 and 2010 from the table embedded in text.

    The function is deliberately generic: it scans every line of the provided text
    and looks for a pattern like
        |<year> net revenue|$ <number>
    and returns a dictionary {year: value}
    """
    # Remove commas inside numbers in case they appear (e.g. 1,234.5)
    clean = text.replace(',', '')
    pattern = re.compile(r"\|\s*(\d{4})\s+net\s+revenue\s*\|\s*\$?\s*([\d\.]+)")
    revenues = {}
    for match in pattern.finditer(clean):
        year = int(match.group(1))
        amount = float(match.group(2))
        revenues[year] = amount
    if 2009 not in revenues or 2010 not in revenues:
        raise ValueError("Could not find both 2009 and 2010 net revenue figures in the text.")
    return revenues


def compute_growth_rate(start_value: float, end_value: float) -> float:
    """Return the growth rate as a percentage rounded to one decimal place."""
    growth = (end_value - start_value) / start_value * 100
    return round(growth, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute growth rate in net revenue from 2009 to 2010.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # The scenario description and table are given below as a single multi-line string so
    # that the code derives the answer instead of hard-coding it.
    scenario_with_table = textwrap.dedent("""
        entergy texas , inc .
        and subsidiaries management 2019s financial discussion and analysis gross operating revenues , fuel and purchased power expenses , and other regulatory charges gross operating revenues increased primarily due to the base rate increases and the volume/weather effect , as discussed above .
        fuel and purchased power expenses increased primarily due to an increase in demand coupled with an increase in deferred fuel expense as a result of lower fuel refunds in 2011 versus 2010 , partially offset by a decrease in the average market price of natural gas .
        other regulatory charges decreased primarily due to the distribution in the first quarter 2011 of $ 17.4 million to customers of the 2007 rough production cost equalization remedy receipts .
        see note 2 to the financial statements for further discussion of the rough production cost equalization proceedings .
        2010 compared to 2009 net revenue consists of operating revenues net of : 1 ) fuel , fuel-related expenses , and gas purchased for resale , 2 ) purchased power expenses , and 3 ) other regulatory charges ( credits ) .
        following is an analysis of the change in net revenue comparing 2010 to 2009 .
        amount ( in millions ) .

        ----
        Table:

        ||amount ( in millions )|
        |-|-|
        |2009 net revenue|$ 485.1|
        |net wholesale revenue|27.7|
        |volume/weather|27.2|
        |rough production cost equalization|18.6|
        |retail electric price|16.3|
        |securitization transition charge|15.3|
        |purchased power capacity|-44.3 ( 44.3 )|
        |other|-5.7 ( 5.7 )|
        |2010 net revenue|$ 540.2|
        ----
    """)

    # Extract figures
    revenues = extract_net_revenues(scenario_with_table)
    growth_rate = compute_growth_rate(revenues[2009], revenues[2010])

    answer = f"{growth_rate}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
