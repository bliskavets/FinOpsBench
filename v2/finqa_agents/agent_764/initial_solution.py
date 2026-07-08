import argparse, re, json, sys, os

def extract_cash_equivalents_change(text: str) -> int:
    """Extract cash and equivalents for 2016 and 2015 and return their difference (2016-2015)."""
    # The easiest anchor is the markdown-like table row beginning with "|cash and equivalents".
    # We capture two monetary amounts that follow. They can contain commas or spaces.
    pattern = re.compile(r"\|\s*cash and equivalents\s*\|\s*\$?\s*([\d,]+)\s*\|\s*\$?\s*([\d,]+)", re.IGNORECASE)
    m = pattern.search(text)
    if not m:
        raise ValueError("Could not locate cash and equivalents row in the provided text.")
    val_2016_raw, val_2015_raw = m.groups()
    # Remove commas and convert to int
    val_2016 = int(val_2016_raw.replace(",", ""))
    val_2015 = int(val_2015_raw.replace(",", ""))
    return val_2016 - val_2015


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    scenario_text = """
liquidity and capital resources the following table summarizes liquidity data as of the dates indicated ( in thousands ) : december 31 , december 31 .

----
Table:

||december 31 2016|december 31 2015|
|-|-|-|
|cash and equivalents|$ 227400|$ 87397|
|total debt ( 1 )|3365687|1599695|
|current maturities ( 2 )|68414|57494|
|capacity under credit facilities ( 3 )|2550000|1947000|
|availability under credit facilities ( 3 )|1019112|1337653|
|total liquidity ( cash and equivalents plus availability on credit facilities )|1246512|1425050|
----

... (remaining narrative omitted for brevity) ...
"""

    change = extract_cash_equivalents_change(scenario_text)

    # Write the answer as a plain string (no newline needed but harmless)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change))

if __name__ == "__main__":
    main()