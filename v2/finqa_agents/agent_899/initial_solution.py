import re
import argparse

SCENARIO = """
management 2019s discussion and analysis supplemental financial information and disclosures income tax matters effective tax rate from continuing operations .

----
Table:

||2017|2016|2015|
|-|-|-|-|
|u.s . gaap|40.1% ( 40.1 % )|30.8% ( 30.8 % )|25.9% ( 25.9 % )|
|adjusted effective income taxrate 2014non-gaap1|30.8% ( 30.8 % )|31.6% ( 31.6 % )|32.3% ( 32.3 % )|
----

adjusted effective income tax rate 2014 non-gaap1 30.8% ( 30.8 % ) 31.6% ( 31.6 % ) 32.3% ( 32.3 % ) 1 .
"""

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def extract_percentage(row_pattern: str, scenario_text: str) -> float:
    """Find the first percentage value (for 2017 column) in the row that matches
    `row_pattern` (case–insensitive regex).
    Returns the numeric percentage as a float.
    """
    for line in scenario_text.splitlines():
        if re.search(row_pattern, line, flags=re.IGNORECASE):
            # the first number like 40.1% or 30.8%
            match = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*%", line)
            if match:
                return float(match.group(1))
    raise ValueError(f"Row matching pattern '{row_pattern}' not found or no percentage value located.")


def compute_difference(scenario_text: str) -> str:
    """Compute the difference between U.S. GAAP effective tax rate and the
    adjusted effective income tax rate (non-GAAP) for 2017. Returns a formatted
    string like '9.3%'."""
    gaap_rate = extract_percentage(r"u\.s\s*\.\s*gaap", scenario_text)
    adjusted_rate = extract_percentage(r"adjusted\s*effective\s*income\s*tax.*non[- ]?gaap", scenario_text)
    difference = round(gaap_rate - adjusted_rate, 1)
    # Ensure we format with one decimal place even for whole numbers
    return f"{difference:.1f}%"


# -----------------------------------------------------------------------------
# Main routine
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the requested tax rate difference and write to output file.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_difference(SCENARIO)

    # Write the answer to the specified output path
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
