import argparse
import re
from typing import List

# --------------------------------------------------------------------------------------
# Step-1  ░▒▓  INITIAL (reference) SCENARIO TEXT  ▓▒░
# --------------------------------------------------------------------------------------
SCENARIO_DESCRIPTION = """
corporate & institutional banking corporate & institutional banking earned $ 1.9 billion in 2011 and $ 1.8 billion in 2010 .
the increase in earnings was primarily due to an improvement in the provision for credit losses , which was a benefit in 2011 , partially offset by a reduction in the value of commercial mortgage servicing rights and lower net interest income .
we continued to focus on adding new clients , increasing cross sales , and remaining committed to strong expense discipline .
asset management group asset management group earned $ 141 million for 2011 compared with $ 137 million for 2010 .
assets under administration were $ 210 billion at december 31 , 2011 and $ 212 billion at december 31 , 2010 .
earnings for 2011 reflected a benefit from the provision for credit losses and growth in noninterest income , partially offset by higher noninterest expense and lower net interest income .
for 2011 , the business delivered strong sales production , grew high value clients and benefitted from significant referrals from other pnc lines of business .
over time and with stabilized market conditions , the successful execution of these strategies and the accumulation of our strong sales performance are expected to create meaningful growth in assets under management and noninterest income .
residential mortgage banking residential mortgage banking earned $ 87 million in 2011 compared with $ 269 million in 2010 .
the decline in earnings was driven by an increase in noninterest expense associated with increased costs for residential mortgage foreclosure- related expenses , primarily as a result of ongoing governmental matters , and lower net interest income , partially offset by an increase in loan originations and higher loans sales revenue .
blackrock our blackrock business segment earned $ 361 million in 2011 and $ 351 million in 2010 .
the higher business segment earnings from blackrock for 2011 compared with 2010 were primarily due to an increase in revenue .
non-strategic assets portfolio this business segment ( formerly distressed assets portfolio ) consists primarily of acquired non-strategic assets that fall outside of our core business strategy .
non-strategic assets portfolio had earnings of $ 200 million in 2011 compared with a loss of $ 57 million in 2010 .
the increase was primarily attributable to a lower provision for credit losses partially offset by lower net interest income .
201cother 201d reported earnings of $ 376 million for 2011 compared with earnings of $ 386 million for 2010 .
"""

# --------------------------------------------------------------------------------------
# Helper – robust extraction of *dollar* figures from the BlackRock sentence.
# --------------------------------------------------------------------------------------

def _get_numbers_from_line(line: str) -> List[int]:
    """Return a list of the *integer* dollar-amounts (no commas) found in a line."""
    return [int(x.replace(",", "")) for x in re.findall(r"\$\s*([0-9,]+)", line)]


def extract_blackrock_total(text: str) -> int:
    """Locate the sentence that mentions BlackRock earnings for 2011 and 2010.

    The source text can have arbitrary line-breaks, extra spaces, etc.  We therefore
    work *line-by-line*: the relevant sentence is the **only** one that contains both
    the tokens «blackrock» and «earned» *and* the year-markers «2011» and «2010».

    Once such a sentence/line is found, we grab the two dollar figures appearing in
    it and return their **sum**.
    """
    for raw_line in text.splitlines():
        line = raw_line.lower()
        if all(keyword in line for keyword in ("blackrock", "earned", "2011", "2010")):
            numbers = _get_numbers_from_line(raw_line)
            if len(numbers) >= 2:
                # By inspection the 1st number belongs to 2011, 2nd to 2010.
                return numbers[0] + numbers[1]

    raise ValueError("Unable to locate BlackRock earnings for 2011 and 2010.")


# --------------------------------------------------------------------------------------
# CLI entry-point – writes final answer to --output
# --------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where answer will be written")
    args = parser.parse_args()

    total = extract_blackrock_total(SCENARIO_DESCRIPTION)

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(total))


if __name__ == "__main__":
    main()
