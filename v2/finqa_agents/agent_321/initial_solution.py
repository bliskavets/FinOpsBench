import argparse
import re

# -----------------------------------------------------------------------------
# Initial solution script.
# The goal is to compute the ratio of the increase in operating profit for
# m&fc to pt&ts from the provided scenario description.
# -----------------------------------------------------------------------------

def extract_increase(text: str, pattern: str) -> float:
    """Extract the numeric value (in millions) that matches the given pattern.
    The first capturing group of the regex *pattern* must return the number.
    """
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find pattern: {pattern}")
    # Remove commas in numbers like "1,234"
    number_str = match.group(1).replace(",", "")
    return float(number_str)


def main():
    # Full scenario text (without the table) ------------------------------------------------
    scenario_text = (
        "operating profit for the segment increased by 15% ( 15 % ) in 2005 compared to 2004 .\n"
        "operating profit increased by $ 80 million at m&fc mainly due to improved performance on fire control and air defense programs .\n"
        "performance on surface systems programs contributed to an increase in operating profit of $ 50 million at ms2 .\n"
        "pt&ts operating profit increased $ 10 million primarily due to improved performance on simulation and training programs .\n"
        "the increase in backlog during 2006 over 2005 resulted primarily from increased orders on certain platform integration programs in pt&ts .\n"
        "space systems space systems 2019 operating results included the following : ( in millions ) 2006 2005 2004 .\n"
        # --- Content that follows is not needed for this particular question, but we keep
        # it to stay faithful to the original scenario description. ------------------------
        "net sales for space systems increased by 16% ( 16 % ) in 2006 compared to 2005 .\n"
        "during the year , sales growth in satellites and strategic & defensive missile systems ( s&dms ) offset declines in space transportation .\n"
        "the $ 1.1 billion growth in satellites sales was mainly due to higher volume on both government and commercial satellite programs .\n"
        "there were five commercial satellite deliveries in 2006 compared to no deliveries in 2005 .\n"
        "higher volume in both fleet ballistic missile and missile defense programs accounted for the $ 114 million sales increase at s&dms .\n"
        "in space transportation , sales declined $ 102 million primarily due to lower volume in government space transportation activities on the titan and external tank programs .\n"
        "increased sales on the atlas evolved expendable launch vehicle launch capabilities ( elc ) contract partially offset the lower government space transportation sales .\n"
        "net sales for space systems increased by 7% ( 7 % ) in 2005 compared to 2004 .\n"
        "during the year , sales growth in satellites and s&dms offset declines in space transportation .\n"
        "the $ 410 million increase in satellites sales was due to higher volume on government satellite programs that more than offset declines in commercial satellite activities .\n"
        "there were no commercial satellite deliveries in 2005 , compared to four in 2004 .\n"
        "increased sales of $ 235 million in s&dms were attributable to the fleet ballistic missile and missile defense programs .\n"
        "the $ 180 million decrease in space transportation 2019s sales was mainly due to having three atlas launches in 2005 compared to six in 2004 .\n"
        "operating profit for the segment increased 22% ( 22 % ) in 2006 compared to 2005 .\n"
        "operating profit increased in satellites , space transportation and s&dms .\n"
        "the $ 72 million growth in satellites operating profit was primarily driven by the volume and performance on government satellite programs and commercial satellite deliveries .\n"
        "in space transportation , the $ 39 million growth in operating profit was attributable to improved performance on the atlas program resulting from risk reduction activities , including the first quarter definitization of the elc contract .\n"
        "in s&dms , the $ 26 million increase in operating profit was due to higher volume and improved performance on both the fleet ballistic missile and missile defense programs .\n"
        "operating profit for the segment increased 25% ( 25 % ) in 2005 compared to 2004 .\n"
        "operating profit increased in space transportation , s&dms and satellites .\n"
        "in space transportation , the $ 60 million increase in operating profit was primarily attributable to improved performance on the atlas vehicle program .\n"
        "satellites 2019 operating profit increased $ 35 million due to the higher volume and improved performance on government satellite programs , which more than offset the decreased operating profit due to the decline in commercial satellite deliveries .\n"
        "the $ 20 million increase in s&dms was attributable to higher volume on fleet ballistic missile and missile defense programs .\n"
        "in december 2006 , we completed a transaction with boeing to form ula , a joint venture which combines the production , engineering , test and launch operations associated with u.s .\n"
        "government launches of our atlas launch vehicles and boeing 2019s delta launch vehicles ( see related discussion on our 201cspace business 201d under 201cindustry considerations 201d ) .\n"
        "we are accounting for our investment in ula under the equity method of accounting .\n"
        "as a result , our share of the net earnings or losses of ula are included in other income and expenses , and we will no longer recognize sales related to launch vehicle services provided to the u.s .\n"
        "government .\n"
        "in 2006 , we recorded sales to the u.s .\n"
        "government for atlas launch services totaling approximately $ 600 million .\n"
        "we have retained the right to market commercial atlas launch services .\n"
        "we contributed assets to ula , and ula assumed liabilities related to our atlas business in exchange for our 50% ( 50 % ) ownership interest .\n"
        "the net book value of the assets contributed and liabilities assumed was approximately $ 200 million at ."
    )

    # Patterns for m&fc and pt&ts increases (case-insensitive)
    pattern_mfc = r"operating profit increased by \$\s*([\d.,]+)\s*million\s+at\s+m&fc"
    pattern_ptts = r"pt&ts operating profit increased \$\s*([\d.,]+)\s*million"

    mfc_increase = extract_increase(scenario_text, pattern_mfc)
    ptts_increase = extract_increase(scenario_text, pattern_ptts)

    ratio = mfc_increase / ptts_increase

    # If the ratio is effectively an integer (e.g., 8.0) output it without decimal part
    if abs(ratio - round(ratio)) < 1e-9:
        answer = str(int(round(ratio)))
    else:
        answer = str(ratio)

    # Handle CLI ---------------------------------------------------------------
    parser = argparse.ArgumentParser("Compute ratio of increases in operating profit for m&fc to pt&ts")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored")
    args = parser.parse_args()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
