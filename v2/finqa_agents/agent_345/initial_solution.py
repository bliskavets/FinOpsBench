import argparse
import re
import sys


SCENARIO = r"""
and penalties , resulting in a liability of $ 1 million for interest and penalties as of december 31 , 2018 .
in 2017 , there was a net decrease in income tax expense of $ 1 million for interest and penalties , resulting in no material liability for interest and penalties as of december 31 , 2017 .
the 2017 changes in interest and penalties related to statute of limitation expirations .
in 2016 , there was a net decrease in income tax expense of $ 2 million for interest and penalties , resulting in a total liability of $ 1 million for interest and penalties as of december 31 , 2016 .
the 2016 changes in interest and penalties related to reductions in prior year tax positions and settlement with a taxing authority .
"""

TABLE = r"""
|jurisdiction united states ( 1 )|jurisdiction 2011|jurisdiction -|2017|
|-|-|-|-|
|connecticut|2016|-|2017|
|mississippi|2012|-|2017|
|virginia ( 1 )|2011|-|2017|
"""


def extract_liability_for_2017(text: str) -> str:
    """Extract the liability amount for interest and penalties as of December 31, 2017.

    The function first looks for an explicit numeric figure (e.g. "$ 3 million") that is tied to
    the 2017 date. If no such numeric figure exists, it looks for qualitative phrases such as
    "no material liability" which implies a value of 0.
    """
    # 1) Try to capture an explicit numeric amount linked with the 2017 date.
    numeric_pattern = re.compile(
        r"liability\s+of\s+\$?\s*([0-9]+(?:\.[0-9]+)?)\s+million[^\n\.]*?as of december 31\s*,\s*2017",
        re.IGNORECASE,
    )
    match = numeric_pattern.search(text)
    if match:
        # Return the captured numeric value without any trailing zeros if possible.
        number = match.group(1)
        if number.endswith('.0'):
            number = number[:-2]
        return number

    # 2) Check for qualitative statement implying zero.
    qualitative_pattern = re.compile(
        r"no material liability[^\n\.]*?as of december 31\s*,\s*2017",
        re.IGNORECASE,
    )
    if qualitative_pattern.search(text):
        return "0"

    # 3) If neither pattern matches, raise an error because the required information is missing.
    raise ValueError("Could not determine the liability for interest and penalties as of December 31, 2017 from the provided text.")


def main():
    parser = argparse.ArgumentParser(description="Extract liability for interest and penalties as of Dec 31, 2017")
    parser.add_argument("--output", required=True, help="Path to save the answer")
    args = parser.parse_args()

    answer = extract_liability_for_2017(SCENARIO)

    # Write the answer to the specified output file.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
