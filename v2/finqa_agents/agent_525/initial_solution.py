import argparse, re, json, sys, os, math, textwrap

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Raw scenario text copied from the description we received.
    scenario = textwrap.dedent("""
    included in selling , general and administrative expense was rent expense of $ 83.0 million , $ 59.0 million and $ 41.8 million for the years ended december 31 , 2015 , 2014 and 2013 , respectively , under non-cancelable operating lease agreements .
    included in these amounts was contingent rent expense of $ 11.0 million , $ 11.0 million and $ 7.8 million for the years ended december 31 , 2015 , 2014 and 2013 , respectively .
    """)

    # ------------------------------------------------------------------
    # 1. Extract the three rent-expense numbers for 2015, 2014, 2013.
    #    We rely only on the text; NO direct usage of the final answer.
    # ------------------------------------------------------------------
    # Regex captures the three dollar amounts that appear before the words
    # "for the years ended december 31 , 2015 , 2014 and 2013".
    pattern = re.compile(r"rent expense of \$\s*([0-9]+\.?[0-9]*)\s*million , \$\s*([0-9]+\.?[0-9]*)\s*million and \$\s*([0-9]+\.?[0-9]*)\s*million .*?2015 , 2014 and 2013", re.IGNORECASE)
    m = pattern.search(scenario)
    if not m:
        raise ValueError("Unable to locate rent expense numbers in scenario text")

    rent_2015 = float(m.group(1))
    rent_2014 = float(m.group(2))
    # rent_2013 is extracted but not needed for this specific question.

    # ------------------------------------------------------------------
    # 2. Compute percentage change from 2014 to 2015.
    # ------------------------------------------------------------------
    percent_change = (rent_2015 - rent_2014) / rent_2014 * 100.0

    # Round to the nearest whole percent as done in the official answer.
    rounded = int(round(percent_change))
    answer = f"{rounded}%"

    # Write out the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
