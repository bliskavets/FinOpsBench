import argparse
import re
import json

SCENARIO_DESCRIPTION = r"""
the company has elected the fair-value option where the interest-rate risk of such liabilities is economically hedged with derivative contracts or the proceeds are used to purchase financial assets that will also be accounted for at fair value through earnings .
...
these msrs , which totaled $ 5.7 billion and $ 8.4 billion as of december 31 , 2008 and december 31 , 2007 , respectively , are classified as mortgage servicing rights on citigroup 2019s consolidated balance sheet .
changes in fair value of msrs are recorded in commissions and fees in the company 2019s consolidated statement of income. .
"""


def extract_msrs_values(text: str):
    """Search the scenario description for the sentence that contains the MSRS values
    and return the two numbers (for 2008 and 2007) in billions as floats."""
    # We will make the text lowercase to simplify matching
    lower = text.lower()

    # The MSRS sentence contains the keywords "msrs" and "totaled" and two dollar amounts followed by "billion"
    # Example fragment: "msrs , which totaled $ 5.7 billion and $ 8.4 billion as of december 31 , 2008 and december 31 , 2007 , respectively"
    pattern = re.compile(r"msrs[\s\S]{0,120}?totaled\s*\$\s*([0-9\.]+)\s*billion\s*and\s*\$\s*([0-9\.]+)\s*billion", re.IGNORECASE)
    m = pattern.search(lower)
    if not m:
        raise ValueError("Could not find MSRS values in the scenario description")
    val_2008 = float(m.group(1))
    val_2007 = float(m.group(2))
    return val_2008, val_2007


def compute_ratio(val_2008: float, val_2007: float) -> float:
    """Return ratio rounded to two decimal places"""
    if val_2007 == 0:
        raise ZeroDivisionError("MSRS value for 2007 is zero, cannot compute ratio")
    return round(val_2008 / val_2007, 2)


def main():
    parser = argparse.ArgumentParser(description="Compute the ratio of MSRS 2008 to 2007.")
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    val_2008, val_2007 = extract_msrs_values(SCENARIO_DESCRIPTION)
    ratio = compute_ratio(val_2008, val_2007)

    with open(args.output, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()