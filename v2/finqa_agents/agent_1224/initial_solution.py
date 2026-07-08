import argparse
import re

SCENARIO_DESCRIPTION = """
stock performance graph * $ 100 invested on december 31 , 2011 in our stock or in the relevant index , including reinvestment of dividends .
fiscal year ended december 31 , 2016 .
( 1 ) delphi automotive plc ( 2 ) s&p 500 2013 standard & poor 2019s 500 total return index ( 3 ) automotive supplier peer group 2013 russell 3000 auto parts index , including american axle & manufacturing , borgwarner inc. , cooper tire & rubber company , dana inc. , delphi automotive plc , dorman products inc. , federal-mogul corp. , ford motor co. , general motors co. , gentex corp. , gentherm inc. , genuine parts co. , goodyear tire & rubber co. , johnson controls international plc , lear corp. , lkq corp. , meritor inc. , standard motor products inc. , stoneridge inc. , superior industries international , tenneco inc. , tesla motors inc. , tower international inc. , visteon corp. , and wabco holdings inc .
company index december 31 , december 31 , december 31 , december 31 , december 31 , december 31 .

dividends the company has declared and paid cash dividends of $ 0.25 and $ 0.29 per ordinary share in each quarter of 2015 and 2016 , respectively .
in addition , in january 2017 , the board of directors declared a regular quarterly cash dividend of $ 0.29 per ordinary share , payable on february 15 , 2017 to shareholders of record at the close of business on february 6 , 2017. .
"""

def extract_dividends(text: str):
    """Extract the two consecutive dividend amounts mentioned for 2015 and 2016.
    Returns a tuple (div_2015, div_2016) as floats."""
    # We focus on the sentence that contains "cash dividends of" and "and"
    pattern = re.compile(r"cash dividends of\s*\$\s*([0-9]+\.[0-9]+)\s*and\s*\$\s*([0-9]+\.[0-9]+)", re.IGNORECASE)
    m = pattern.search(text)
    if not m:
        raise ValueError("Could not extract dividend amounts from scenario description")
    first, second = map(float, m.groups())
    return first, second

def compute_percentage_increase(old: float, new: float) -> int:
    """Compute percentage increase, rounded to nearest integer."""
    increase = (new - old) / old * 100
    return round(increase)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    div_2015, div_2016 = extract_dividends(SCENARIO_DESCRIPTION)
    percent_increase = compute_percentage_increase(div_2015, div_2016)
    answer = f"{percent_increase}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()