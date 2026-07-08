import argparse
import re
import textwrap


def extract_first_dollar_number(target_keywords, scenario):
    """Helper to locate the first dollar-denominated figure in the sentence
    that contains *all* of the provided keywords (case-insensitive).
    Returns the extracted number as a float.
    """
    for line in scenario.split("\n"):
        lline = line.lower()
        if all(k.lower() in lline for k in target_keywords):
            # Look for numbers that are preceded by a dollar sign. This avoids
            # picking up year or date figures (e.g., 2012, 31, 2011).
            matches = re.findall(r"\$\s*(\d+\.\d+)", line)
            if matches:
                return float(matches[0])  # first dollar number in that sentence
    raise ValueError(f"Could not find a dollar amount for keywords {target_keywords}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Scenario excerpt (only the relevant paragraphs are necessary).
    scenario = textwrap.dedent(
        """
        under the terms of the mrrp , the company is required to fund the plan with a minimum annual contribution of $ 0.8 million until it is fully funded .
        all benefits to be paid under the mrrp are based on reasonable actuarial assumptions which are based upon the amounts that are available and are expected to be available to pay benefits .
        total contributions to the plan were $ 0.8 million for each of 2010 through 2012 .
        at december 31 , 2012 and 2011 , the obligation for the mrrp totaled $ 22.7 million and $ 21.6 million , respectively .
        assets with a fair value of $ 18.4 million and $ 17.7 million have been allocated to this plan at december 31 , 2012 and 2011 , respectively , and are included in marketable securities and cash and cash equivalents in the consolidated balance sheets .
        """
    )

    # Extract the 2012 obligation and asset figures (both are in millions of USD)
    obligation_2012 = extract_first_dollar_number(["obligation", "mrrp", "2012"], scenario)
    assets_2012 = extract_first_dollar_number(["assets", "fair value", "2012"], scenario)

    ratio = assets_2012 / obligation_2012
    ratio_rounded = round(ratio + 1e-9, 2)  # add epsilon to avoid 0.80 due to fp

    with open(args.output, "w") as f:
        f.write(f"{ratio_rounded}")


if __name__ == "__main__":
    main()
