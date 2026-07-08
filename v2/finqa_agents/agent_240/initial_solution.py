import argparse, re, json, sys, os, math, textwrap

def extract_rents(scenario_text):
    """Parse the markdown style table and return a dict year->rent(float)"""
    # pattern: |2006|96.9% ( 96.9 % )|$ 4.17|
    pattern = re.compile(r"\|(\d{4})\|[^|]*\|\$?\s*([0-9]+\.[0-9]+)")
    rents = {}
    for match in pattern.finditer(scenario_text):
        year = int(match.group(1))
        rent = float(match.group(2))
        rents[year] = rent
    return rents

SCENARIO_TEXT = textwrap.dedent("""
properties 51vornado realty trust industrial properties our dry warehouse/industrial properties consist of seven buildings in new jersey containing approximately 1.5 million square feet .

the properties are encumbered by two cross-collateralized mortgage loans aggregating $ 47179000 as of december 31 , 2006 .

average lease terms range from three to five years .

the following table sets forth the occupancy rate and average annual rent per square foot at the end of each of the past five years .

average annual occupancy rent per as of december 31 , rate square foot .

----
Table:

|as of december 31,|occupancy rate|average annual rent per square foot|
|-|-|-|
|2006|96.9% ( 96.9 % )|$ 4.17|
|2005|100.0% ( 100.0 % )|4.19|
|2004|88.0% ( 88.0 % )|3.96|
|2003|88.0% ( 88.0 % )|3.86|
|2002|100.0% ( 100.0 % )|3.89|
----

220 central park south , new york city we own a 90% ( 90 % ) interest in 220 central park south .
""")


def compute_difference(rents, year_new, year_old):
    if year_new not in rents or year_old not in rents:
        raise ValueError("Required years not in rents data")
    diff = rents[year_new] - rents[year_old]
    # Round to 2 decimals as monetary value
    return round(diff, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    rents = extract_rents(SCENARIO_TEXT)
    diff = compute_difference(rents, 2005, 2004)
    # Ensure formatting like 0.23 (no trailing zeros beyond 2 decimals)
    answer_str = f"{diff:.2f}".rstrip('0').rstrip('.') if '.' in f"{diff:.2f}" else str(diff)

    with open(args.output, 'w') as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()
