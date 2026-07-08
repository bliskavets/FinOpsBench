import argparse
import re

# Scenario description string (from prompt)
SCENARIO_TEXT = (
    "2018 emerson annual report | 51 as of september 30 , 2018 , 1874750 shares awarded primarily in 2016 were outstanding , contingent on the company achieving its performance objectives through 2018 .\n"
    "the objectives for these shares were met at the 97 percent level at the end of 2018 and 1818508 shares will be distributed in early 2019 .\n"
    "additionally , the rights to receive a maximum of 2261700 and 2375313 common shares were awarded in 2018 and 2017 , respectively , under the new performance shares program , and are outstanding and contingent upon the company achieving its performance objectives through 2020 and 2019 , respectively .\n"
    "incentive shares plans also include restricted stock awards which involve distribution of common stock to key management employees subject to cliff vesting at the end of service periods ranging from three to ten years .\n"
    "the fair value of restricted stock awards is determined based on the average of the high and low market prices of the company 2019s common stock on the date of grant , with compensation expense recognized ratably over the applicable service period .\n"
    "in 2018 , 310000 shares of restricted stock vested as a result of participants fulfilling the applicable service requirements .\n"
    "consequently , 167837 shares were issued while 142163 shares were withheld for income taxes in accordance with minimum withholding requirements .\n"
    "as of september 30 , 2018 , there were 1276200 shares of unvested restricted stock outstanding .\n"
    "the total fair value of shares distributed under incentive shares plans was $ 20 , $ 245 and $ 11 , respectively , in 2018 , 2017 and 2016 , of which $ 9 , $ 101 and $ 4 was paid in cash , primarily for tax withholding .\n"
    "as of september 30 , 2018 , 10.3 million shares remained available for award under incentive shares plans .\n"
    "changes in shares outstanding but not yet earned under incentive shares plans during the year ended september 30 , 2018 follow ( shares in thousands ; assumes 100 percent payout of unvested awards ) : average grant date shares fair value per share .\n"
    "----\n"
    "Table:\n"
    "||shares|average grant datefair value per share|\n"
    "|-|-|-|\n"
    "|beginning of year|4999|$ 50.33|\n"
    "|granted|2295|$ 63.79|\n"
    "|earned/vested|-310 ( 310 )|$ 51.27|\n"
    "|canceled|-86 ( 86 )|$ 56.53|\n"
    "|end of year|6898|$ 54.69|\n"
    "----\n"
    "total compensation expense for stock options and incentive shares was $ 216 , $ 115 and $ 159 for 2018 , 2017 and 2016 , respectively , of which $ 5 and $ 14 was included in discontinued operations for 2017 and 2016 , respectively .\n"
    "the increase in expense for 2018 reflects an increase in the company 2019s stock price and progress toward achieving its performance objectives .\n"
    "the decrease in expense for 2017 reflects the impact of changes in the stock price .\n"
    "income tax benefits recognized in the income statement for these compensation arrangements during 2018 , 2017 and 2016 were $ 42 , $ 33 and $ 45 , respectively .\n"
    "as of september 30 , 2018 , total unrecognized compensation expense related to unvested shares awarded under these plans was $ 182 , which is expected to be recognized over a weighted-average period of 1.1 years .\n"
    "in addition to the employee stock option and incentive shares plans , in 2018 the company awarded 12228 shares of restricted stock and 2038 restricted stock units under the restricted stock plan for non-management directors .\n"
    "as of september 30 , 2018 , 159965 shares were available for issuance under this plan .\n"
    "( 16 ) common and preferred stock at september 30 , 2018 , 37.0 million shares of common stock were reserved for issuance under the company 2019s stock-based compensation plans .\n"
    "during 2018 , 15.1 million common shares were purchased and 2.6 million treasury shares were reissued .\n"
    "in 2017 , 6.6 million common shares were purchased and 5.5 million treasury shares were reissued .\n"
    "at september 30 , 2018 and 2017 , the company had 5.4 million shares of $ 2.50 par value preferred stock authorized , with none issued. ."
)

def extract_int(match_group: str) -> int:
    """Remove commas and convert to int"""
    return int(match_group.replace(",", "").strip())


def compute_remaining_years(text: str) -> float:
    """Compute remaining years of stock issuance based on current availability and recent issuance rate."""
    # Regex for awarded shares and units in 2018 under restricted stock plan for non-management directors
    award_pattern = re.compile(
        r"in 2018 the company awarded ([\d,]+) shares of restricted stock and ([\d,]+) restricted stock units",
        re.IGNORECASE,
    )
    # Regex for available shares at the same date under the plan
    available_pattern = re.compile(
        r"as of september 30 , 2018 , ([\d,]+) shares were available for issuance under this plan",
        re.IGNORECASE,
    )

    award_match = award_pattern.search(text)
    available_match = available_pattern.search(text)

    if not award_match or not available_match:
        raise ValueError("Required information not found in scenario text.")

    shares_awarded = extract_int(award_match.group(1))
    units_awarded = extract_int(award_match.group(2))
    total_awarded = shares_awarded + units_awarded  # annual issuance rate

    shares_available = extract_int(available_match.group(1))

    # Compute years remaining as a float with one decimal place (rounded to nearest 0.1)
    years_remaining = round(shares_available / total_awarded, 1)
    return years_remaining


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    years = compute_remaining_years(SCENARIO_TEXT)
    answer = f"{years}"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()