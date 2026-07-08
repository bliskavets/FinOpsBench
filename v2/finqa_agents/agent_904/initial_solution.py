import argparse
import re

# ---------------------------------------------------------------------------- #
# Initial solution script                                                       #
# ---------------------------------------------------------------------------- #
# This script represents the *reasoned* way a human (or a classical program)   #
# would solve the task given ONLY the textual scenario that the later agent    #
# will receive. The value is *not* hard-coded – it is computed from the numbers #
# present in the scenario description.                                         #
# ---------------------------------------------------------------------------- #

SCENARIO_TEXT = """
hr solutions .

----
Table:

|years ended december 31,|2010|2009|2008|
|-|-|-|-|
|revenue|$ 2111|$ 1267|$ 1356|
|operating income|234|203|208|
|operating margin|11.1% ( 11.1 % )|16.0% ( 16.0 % )|15.3% ( 15.3 % )|
----

in october 2010 , we completed the acquisition of hewitt , one of the world 2019s leading human resource consulting and outsourcing companies .
hewitt operates globally together with aon 2019s existing consulting and outsourcing operations under the newly created aon hewitt brand .
hewitt 2019s operating results are included in aon 2019s results of operations beginning october 1 , 2010 .
our hr solutions segment generated approximately 25% ( 25 % ) of our consolidated total revenues in 2010 and provides a broad range of human capital services , as follows : consulting services : 2022 health and benefits advises clients about how to structure , fund , and administer employee benefit programs that attract , retain , and motivate employees .
"""


def extract_hr_revenue_2010(text: str) -> float:
    """Extract the 2010 revenue number from the table contained in the scenario
    text.  Returns the value as a float (in millions).
    """
    # The table row starts with "|revenue|$ 2111|".  We capture the first numeric
    # value after the dollar sign.
    pattern = r"\|\s*revenue\s*\|\s*\$?\s*([0-9,]+)"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not find HR Solutions 2010 revenue in scenario text")
    # Remove thousands separators if any and convert to float
    number_str = match.group(1).replace(",", "")
    return float(number_str)


def extract_hr_percentage(text: str) -> float:
    """Extract the percentage of consolidated revenue attributed to HR Solutions
    (e.g. the "25%" figure).  Returns the value as a float percentage (0-100).
    """
    # Search for a number followed by '%' close to the words "hr solutions" and
    # "generated" (appears in the narrative part).
    pattern = r"hr solutions[^\n]*?generated[^\n]*?([0-9]+(?:\.[0-9]+)?)\s*%"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not find HR Solutions percentage in scenario text")
    return float(match.group(1))


def compute_total_revenue(hr_revenue: float, percent: float) -> float:
    """Compute total consolidated revenue given segment revenue and percentage."""
    if percent == 0:
        raise ValueError("Percentage cannot be zero")
    return hr_revenue / (percent / 100.0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Step 1: extract HR Solutions revenue for 2010 from the table
    hr_revenue_2010 = extract_hr_revenue_2010(SCENARIO_TEXT)

    # Step 2: extract the share (percentage) that HR Solutions represents
    hr_percentage = extract_hr_percentage(SCENARIO_TEXT)

    # Step 3: compute total consolidated revenue
    total_revenue_2010 = compute_total_revenue(hr_revenue_2010, hr_percentage)

    # The question asks for the total revenue "(in millions)".  We'll keep one
    # decimal as in the reference answer.
    answer_str = f"{total_revenue_2010:.1f}"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
