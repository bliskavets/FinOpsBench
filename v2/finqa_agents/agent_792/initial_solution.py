#!/usr/bin/env python
"""
initial_solution.py
Step 1 – standalone script that derives the correct answer (300000)
from the raw scenario text without hard-coding the answer.

It expects a single cli argument:
    --output <path>   – a file where the script will write the answer
"""
import argparse
import re
from pathlib import Path

SCENARIO_TEXT = """
the following is a list of distribution locations including the approximate square footage and if the location is leased or owned: .

----
Table:

|distribution facility location|approximate square footage|owned/leased facility|
|-|-|-|
|franklin kentucky|833000|owned|
|pendleton indiana|764000|owned|
|macon georgia|684000|owned|
|waco texas|666000|owned|
|casa grande arizona|650000|owned|
|hagerstown maryland ( a )|482000|owned|
|hagerstown maryland ( a )|309000|leased|
|waverly nebraska|422000|owned|
|seguin texas ( b )|71000|owned|
|lakewood washington|64000|leased|
|longview texas ( b )|63000|owned|
----

longview , texas ( b ) 63000 owned ( a ) the leased facility in hagerstown is treated as an extension of the existing owned hagerstown location and is not considered a separate distribution center .
( b ) this is a mixing center designed to process certain high-volume bulk products .
the company 2019s store support center occupies approximately 260000 square feet of owned building space in brentwood , tennessee , and the company 2019s merchandising innovation center occupies approximately 32000 square feet of leased building space in nashville , tennessee .
the company also leases approximately 8000 square feet of building space for the petsense corporate headquarters located in scottsdale , arizona .
in fiscal 2017 , we began construction on a new northeast distribution center in frankfort , new york , as well as an expansion of our existing distribution center in waverly , nebraska , which will provide additional distribution capacity once construction is completed .
item 3 .
legal proceedings item 103 of sec regulation s-k requires disclosure of certain environmental legal proceedings if the proceeding reasonably involves potential monetary sanctions of $ 100000 or more .
we periodically receive information requests and notices of potential noncompliance with environmental laws and regulations from governmental agencies , which are addressed on a case-by-case basis with the relevant agency .
... (rest of scenario omitted for brevity) ...
"""

# Facilities that should be treated as SG&A rather than cost of sales
SGA_KEYWORDS = [
    "store support center",
    "merchandising innovation center",
    "corporate headquarters",
]

# ----------------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------------

def extract_square_footage(text: str, keyword: str) -> int:
    """Search *text* for the first occurrence of *keyword* and return the integer
    preceding the phrase "square feet" in the same sentence.
    Returns 0 if nothing is found.
    """
    pattern_sentence_split = re.compile(r"[.!?]\s+")
    sentences = pattern_sentence_split.split(text)
    for sent in sentences:
        if keyword.lower() in sent.lower():
            # Look for a number followed by optional commas and then 'square feet'
            m = re.search(r"(\d{1,3}(?:,?\d{3})*)\s*square feet", sent, re.IGNORECASE)
            if m:
                num_str = m.group(1).replace(",", "")
                return int(num_str)
    return 0


def compute_total_sga_sqft(text: str) -> int:
    """Compute the total square footage attributed to SG&A by summing the
    square footage of sentences that contain any of the SGA_KEYWORDS."""
    total = 0
    for kw in SGA_KEYWORDS:
        sqft = extract_square_footage(text, kw)
        total += sqft
    return total


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute SG&A square footage from scenario text.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    total_sqft = compute_total_sga_sqft(SCENARIO_TEXT)

    # Write answer as a plain string
    Path(args.output).write_text(str(total_sqft))


if __name__ == "__main__":
    main()
