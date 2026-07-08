import argparse
import re

# Full scenario description (without the table) taken from the prompt. In a real
# setting this would be provided as an external input, but for the purposes of
# the deterministic initial solution we embed it directly and parse it.
SCENARIO_TEXT = (
    "investment policy , which is described more fully in note 15 employee benefit plans in the notes to consolidated financial statements in item 8 of this report .\n"
    "we calculate the expense associated with the pension plan and the assumptions and methods that we use include a policy of reflecting trust assets at their fair market value .\n"
    "on an annual basis , we review the actuarial assumptions related to the pension plan , including the discount rate , the rate of compensation increase and the expected return on plan assets .\n"
    "the discount rate and compensation increase assumptions do not significantly affect pension expense .\n"
    "however , the expected long-term return on assets assumption does significantly affect pension expense .\n"
    "our expected long- term return on plan assets for determining net periodic pension expense has been 8.25% ( 8.25 % ) for the past three years .\n"
    "the expected return on plan assets is a long-term assumption established by considering historical and anticipated returns of the asset classes invested in by the pension plan and the allocation strategy currently in place among those classes .\n"
    "while this analysis gives appropriate consideration to recent asset performance and historical returns , the assumption represents a long-term prospective return .\n"
    "we review this assumption at each measurement date and adjust it if warranted .\n"
    "for purposes of setting and reviewing this assumption , 201clong- term 201d refers to the period over which the plan 2019s projected benefit obligation will be disbursed .\n"
    "while year-to-year annual returns can vary significantly ( rates of return for the reporting years of 2009 , 2008 , and 2007 were +20.61% ( +20.61 % ) , -32.91% ( -32.91 % ) , and +7.57% ( +7.57 % ) , respectively ) , the assumption represents our estimate of long-term average prospective returns .\n"
    "our selection process references certain historical data and the current environment , but primarily utilizes qualitative judgment regarding future return expectations .\n"
    "recent annual returns may differ but , recognizing the volatility and unpredictability of investment returns , we generally do not change the assumption unless we modify our investment strategy or identify events that would alter our expectations of future returns .\n"
    "to evaluate the continued reasonableness of our assumption , we examine a variety of viewpoints and data .\n"
    "various studies have shown that portfolios comprised primarily of us equity securities have returned approximately 10% ( 10 % ) over long periods of time , while us debt securities have returned approximately 6% ( 6 % ) annually over long periods .\n"
    "application of these historical returns to the plan 2019s allocation of equities and bonds produces a result between 8% ( 8 % ) and 8.5% ( 8.5 % ) and is one point of reference , among many other factors , that is taken into consideration .\n"
    "we also examine the plan 2019s actual historical returns over various periods .\n"
    "recent experience is considered in our evaluation with appropriate consideration that , especially for short time periods , recent returns are not reliable indicators of future returns , and in many cases low returns in recent time periods are followed by higher returns in future periods ( and vice versa ) .\n"
    "acknowledging the potentially wide range for this assumption , we also annually examine the assumption used by other companies with similar pension investment strategies , so that we can ascertain whether our determinations markedly differ from other observers .\n"
    "in all cases , however , this data simply informs our process , which places the greatest emphasis on our qualitative judgment of future investment returns , given the conditions existing at each annual measurement date .\n"
    "the expected long-term return on plan assets for determining net periodic pension cost for 2009 was 8.25% ( 8.25 % ) , unchanged from 2008 .\n"
    "during 2010 , we intend to decrease the midpoint of the plan 2019s target allocation range for equities by approximately five percentage points .\n"
    "as a result of this change and taking into account all other factors described above , pnc will change the expected long-term return on plan assets to 8.00% ( 8.00 % ) for determining net periodic pension cost for 2010 .\n"
    "under current accounting rules , the difference between expected long-term returns and actual returns is accumulated and amortized to pension expense over future periods .\n"
    "each one percentage point difference in actual return compared with our expected return causes expense in subsequent years to change by up to $ 8 million as the impact is amortized into results of operations .\n"
    "the table below reflects the estimated effects on pension expense of certain changes in annual assumptions , using 2010 estimated expense as a baseline .\n"
    "we currently estimate a pretax pension expense of $ 41 million in 2010 compared with pretax expense of $ 117 million in 2009 .\n"
    "this year-over-year reduction was primarily due to the amortization impact of the favorable 2009 investment returns as compared with the expected long-term return assumption .\n"
    "our pension plan contribution requirements are not particularly sensitive to actuarial assumptions .\n"
    "investment performance has the most impact on contribution requirements and will drive the amount of permitted contributions in future years .\n"
    "also , current law , including the provisions of the pension protection act of 2006 , sets limits as to both minimum and maximum contributions to the plan .\n"
    "we expect that the minimum required contributions under the law will be zero for 2010 .\n"
    "we maintain other defined benefit plans that have a less significant effect on financial results , including various .\n"
)


def extract_pretax_expenses(text: str):
    """Extract pretax pension expenses for the years 2009 and 2010. The function
    looks for patterns such as:
        'pretax pension expense of $ 41 million in 2010'
        'pretax expense of $ 117 million in 2009'
    and captures the numeric amount and the year.
    """

    # The pattern captures the amount (group 1) and the year (group 2)
    pattern = re.compile(r"pretax[\w ]*?\$ ?(\d+)\s+million(?:[^0-9]{1,50}?)(2010|2009)", re.IGNORECASE | re.DOTALL)

    expenses = {}
    for amount, year in pattern.findall(text):
        expenses[int(year)] = int(amount)
    return expenses


def main(output_path: str):
    expenses = extract_pretax_expenses(SCENARIO_TEXT)

    # Basic validation: ensure we found both years
    if 2009 not in expenses or 2010 not in expenses:
        raise ValueError("Could not find both 2009 and 2010 pretax pension expenses in the scenario text.")

    decrease = expenses[2009] - expenses[2010]

    # Write the answer (as a string) to the required output file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(decrease))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the decrease in pretax pension expense from 2009 to 2010.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)