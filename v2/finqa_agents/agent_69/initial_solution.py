import argparse
import re
import textwrap
import json

# Scenario text and table as provided in the task description.
SCENARIO_TEXT = textwrap.dedent("""
american tower corporation and subsidiaries notes to consolidated financial statements 2014 ( continued ) the company has selected december 1 as the date to perform its annual impairment test .
in performing its 2005 and 2004 testing , the company completed an internal appraisal and estimated the fair value of the rental and management reporting unit that contains goodwill utilizing future discounted cash flows and market information .
based on the appraisals performed , the company determined that goodwill in its rental and management segment was not impaired .
the company 2019s other intangible assets subject to amortization consist of the following as of december 31 , ( in thousands ) : .

----
Table:

||2005|2004|
|-|-|-|
|acquired customer base and network location intangibles|$ 2606546|$ 1369607|
|deferred financing costs|65623|89736|
|acquired licenses and other intangibles|51703|43404|
|total|2723872|1502747|
|less accumulated amortization|-646560 ( 646560 )|-517444 ( 517444 )|
|other intangible assets net|$ 2077312|$ 985303|
----

the company amortizes its intangible assets over periods ranging from three to fifteen years .
amortization of intangible assets for the years ended december 31 , 2005 and 2004 aggregated approximately $ 136.0 million and $ 97.8 million , respectively ( excluding amortization of deferred financing costs , which is included in interest expense ) .
the company expects to record amortization expense of approximately $ 183.6 million , $ 178.3 million , $ 174.4 million , $ 172.7 million and $ 170.3 million , for the years ended december 31 , 2006 , 2007 , 2008 , 2009 and 2010 , respectively .
these amounts are subject to changes in estimates until the preliminary allocation of the spectrasite purchase price is finalized .
6 .
notes receivable in 2000 , the company loaned tv azteca , s.a .
de c.v .
( tv azteca ) , the owner of a major national television network in mexico , $ 119.8 million .
""")

def extract_accumulated_amortization_2005(text: str) -> float:
    """Extract the 2005 accumulated amortization figure (in millions) from the table."""
    # Locate the line that starts with 'less accumulated amortization'
    pattern = re.compile(r"less accumulated amortization[^\n]*?([\d,]+)")
    m = pattern.search(text.lower())
    if not m:
        raise ValueError("Could not find accumulated amortization for 2005 in the scenario text.")
    # The captured group is the number in thousands. Remove commas.
    number_thousands = int(m.group(1).replace(',', ''))
    # Convert to millions.
    return number_thousands / 1000.0


def extract_amortization_expenses_2006_2007(text: str) -> tuple[float, float]:
    """Extract the expected amortization expenses for 2006 and 2007 (both in millions)."""
    # Find all occurrences of "$ <number> million" in the text.
    amounts = [float(x) for x in re.findall(r"\$\s*([\d]+(?:\.\d+)?)\s*million", text)]
    # The list contains, in order: 136.0 (2005 actual), 97.8 (2004 actual),
    # then the expected amounts for 2006-2010.
    if len(amounts) < 4:
        raise ValueError("Could not locate enough 'million' amounts in the scenario text.")
    amort_2006 = amounts[2]
    amort_2007 = amounts[3]
    return amort_2006, amort_2007


def compute_accumulated_amortization_end_2007(text: str) -> float:
    base_2005 = extract_accumulated_amortization_2005(text)
    amort_2006, amort_2007 = extract_amortization_expenses_2006_2007(text)
    accumulated_end_2007 = base_2005 + amort_2006 + amort_2007
    # Round to one decimal as required by the answer format.
    return round(accumulated_end_2007, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute accumulated depreciation (amortization) at the end of 2007.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    answer_value = compute_accumulated_amortization_end_2007(SCENARIO_TEXT)
    # Convert to string with one decimal place.
    answer_str = f"{answer_value}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
