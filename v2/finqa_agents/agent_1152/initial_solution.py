import argparse, re, json, sys

def extract_numbers(text: str):
    """Extract increase value (in millions) and percentage from the sentence
    about occupancy and facility costs together with depreciation expense.
    Returns (increase_mn, percent).
    """
    # Restrict to the relevant sentence to avoid accidental captures
    pattern_sentence = re.compile(r"occupancy and facility costs together with depreciation expense[^\.]*", re.I | re.M)
    sentence_match = pattern_sentence.search(text)
    if not sentence_match:
        raise ValueError("Could not locate the relevant sentence in the scenario description.")
    sentence = sentence_match.group(0)

    # Example sentence:
    # "occupancy and facility costs together with depreciation expense increased $ 18 million , or 12% ( 12 % ) compared to 2007 ."

    # Extract dollar increase (millions)
    inc_match = re.search(r"\$\s*([\d\.]+)\s*million", sentence)
    if not inc_match:
        raise ValueError("Could not find the dollar increase in the sentence.")
    increase_mn = float(inc_match.group(1))

    # Extract percent value
    pct_match = re.search(r"([\d\.]+)\s*%", sentence)
    if not pct_match:
        raise ValueError("Could not find the percentage value in the sentence.")
    percent = float(pct_match.group(1))

    return increase_mn, percent


def calculate_2007_cost(increase_mn: float, percent: float) -> float:
    """Given that the 2008 cost is 2007 cost + increase_mn and that
    increase_mn equals percent of 2007 cost, compute the 2007 cost."""
    if percent == 0:
        raise ZeroDivisionError("Percentage cannot be zero.")
    return increase_mn / (percent / 100.0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Scenario description (truncated to only the relevant context for clarity)
    scenario_description = """
    investment advisory revenues earned on the other investment portfolios that we manage decreased $ 3.6 million to $ 522.2 million .
    average assets in these portfolios were $ 142.1 billion during 2008 , up slightly from $ 141.4 billion in 2007 .
    these minor changes , each less than 1% ( 1 % ) , are attributable to the timing of declining equity market valuations and cash flows among our separate account and sub-advised portfolios .
    net inflows , primarily from institutional investors , were $ 13.2 billion during 2008 , including the $ 1.3 billion transferred from the retirement funds to target-date trusts .
    decreases in market valuations , net of income , lowered our assets under management in these portfolios by $ 55.3 billion during 2008 .
    administrative fees increased $ 5.8 million to $ 353.9 million , primarily from increased costs of servicing activities for the mutual funds and their investors .
    changes in administrative fees are generally offset by similar changes in related operating expenses that are incurred to provide services to the funds and their investors .
    our largest expense , compensation and related costs , increased $ 18.4 million or 2.3% ( 2.3 % ) from 2007 .
    this increase includes $ 37.2 million in salaries resulting from an 8.4% ( 8.4 % ) increase in our average staff count and an increase of our associates 2019 base salaries at the beginning of the year .
    at december 31 , 2008 , we employed 5385 associates , up 6.0% ( 6.0 % ) from the end of 2007 , primarily to add capabilities and support increased volume-related activities and other growth over the past few years .
    over the course of 2008 , we slowed the growth of our associate base from earlier plans and the prior year .
    we do not expect the number of our associates to increase in 2009 .
    we also reduced our annual bonuses $ 27.6 million versus the 2007 year in response to recent and ongoing unfavorable financial market conditions that negatively impacted our operating results .
    the balance of the increase is attributable to higher employee benefits and employment- related expenses , including an increase of $ 5.7 million in stock-based compensation .
    entering 2009 , we did not increase the salaries of our highest paid associates .
    after higher spending during the first quarter of 2008 versus 2007 , investor sentiment in the uncertain and volatile market environment caused us to reduce advertising and promotion spending , which for the year was down $ 3.8 million from 2007 .
    we expect to reduce these expenditures for 2009 versus 2008 , and estimate that spending in the first quarter of 2009 will be down about $ 5 million from the fourth quarter of 2008 .
    we vary our level of spending based on market conditions and investor demand as well as our efforts to expand our investor base in the united states and abroad .
    occupancy and facility costs together with depreciation expense increased $ 18 million , or 12% ( 12 % ) compared to 2007 .
    we have been expanding and renovating our facilities to accommodate the growth in our associates to meet business demands .
    other operating expenses were up $ 3.3 million from 2007 .
    we increased our spending $ 9.8 million , primarily for professional fees and information and other third-party services .
    reductions in travel and charitable contributions partially offset these increases .
    our non-operating investment activity resulted in a net loss of $ 52.3 million in 2008 as compared to a net gain of $ 80.4 million in 2007 .
    this change of $ 132.7 million is primarily attributable to losses recognized in 2008 on our investments in sponsored mutual funds , which resulted from declines in financial market values during the year. .
    """

    increase_mn, percent = extract_numbers(scenario_description)
    cost_2007 = calculate_2007_cost(increase_mn, percent)

    # The question asks for the answer in millions of dollars, no formatting beyond plain number.
    answer = str(int(round(cost_2007)))

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()