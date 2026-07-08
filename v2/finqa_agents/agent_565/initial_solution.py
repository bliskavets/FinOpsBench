import argparse, re, textwrap, sys, json

def extract_total_sales_2015(scenario: str) -> float:
    """Return total consumer packaging sales in 2015 in millions"""
    # Look for the markdown like table row starting with |sales|
    # Example row: |sales|$ 2940|$ 3403|$ 3435|
    m = re.search(r"\|\s*sales\s*\|\s*\$?\s*([\d,\.]+)\s*\|", scenario, re.IGNORECASE)
    if not m:
        raise ValueError("Could not find total consumer packaging sales for 2015.")
    val_str = m.group(1).replace(',', '')
    return float(val_str)  # already in millions


def extract_na_sales_2015(scenario: str) -> float:
    """Return North American consumer packaging net sales 2015 in millions"""
    # Example sentence: north american consumer packaging net sales were $ 1.9 billion in 2015
    pattern = re.compile(
        r"north american consumer packaging net sales were \$\s*([\d,\.]+)\s*(billion|million)\s+in\s+2015",
        re.IGNORECASE,
    )
    m = pattern.search(scenario)
    if not m:
        raise ValueError("Could not find NA consumer packaging sales for 2015.")
    number = float(m.group(1).replace(',', ''))
    unit = m.group(2).lower()
    if unit.startswith('billion'):
        number_millions = number * 1000
    else:
        number_millions = number
    return number_millions


def compute_percentage(na_sales_mn: float, total_sales_mn: float) -> str:
    pct = (na_sales_mn / total_sales_mn) * 100
    pct_rounded = round(pct)  # the published answer is rounded to nearest whole %
    return f"{pct_rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The full scenario text (without the table data for other years).
    scenario_text = textwrap.dedent(
        """
        augusta , georgia mill and $ 2 million of costs associated with the sale of the shorewood business .
        consumer packaging .

        ----
        Table:

        |in millions|2015|2014|2013|
        |-|-|-|-|
        |sales|$ 2940|$ 3403|$ 3435|
        |operating profit ( loss )|-25 ( 25 )|178|161|
        ----

        north american consumer packaging net sales were $ 1.9 billion in 2015 compared with $ 2.0 billion in 2014 and $ 2.0 billion in 2013 .
        operating profits were $ 81 million ( $ 91 million excluding the cost associated with the planned conversion of our riegelwood mill to 100% ( 100 % ) pulp production , net of proceeds from the sale of the carolina coated bristols brand , and sheet plant closure costs ) in 2015 compared with $ 92 million ( $ 100 million excluding sheet plant closure costs ) in 2014 and $ 63 million ( $ 110 million excluding paper machine shutdown costs and costs related to the sale of the shorewood business ) in 2013 .
        coated paperboard sales volumes in 2015 were lower than in 2014 reflecting weaker market demand .
        the business took about 77000 tons of market-related downtime in 2015 compared with about 41000 tons in 2014 .
        average sales price realizations increased modestly year over year as competitive pressures in the current year only partially offset the impact of sales price increases implemented in 2014 .
        input costs decreased for energy and chemicals , but wood costs increased .
        planned maintenance downtime costs were $ 10 million lower in 2015 .
        operating costs were higher , mainly due to inflation and overhead costs .
        foodservice sales volumes increased in 2015 compared with 2014 reflecting strong market demand .
        average sales margins increased due to lower resin costs and a more favorable mix .
        operating costs and distribution costs were both higher .
        looking ahead to the first quarter of 2016 , coated paperboard sales volumes are expected to be slightly lower than in the fourth quarter of 2015 due to our exit from the coated bristols market .
        average sales price realizations are expected to be flat , but margins should benefit from a more favorable product mix .
        input costs are expected to be higher for wood , chemicals and energy .
        planned maintenance downtime costs should be $ 4 million higher with a planned maintenance outage scheduled at our augusta mill in the first quarter .
        foodservice sales volumes are expected to be seasonally lower .
        average sales margins are expected to improve due to a more favorable mix .
        operating costs are expected to decrease .
        european consumer packaging net sales in 2015 were $ 319 million compared with $ 365 million in 2014 and $ 380 million in 2013 .
        operating profits in 2015 were $ 87 million compared with $ 91 million in 2014 and $ 100 million in 2013 .
        sales volumes in 2015 compared with 2014 increased in europe , but decreased in russia .
        average sales margins improved in russia due to slightly higher average sales price realizations and a more favorable mix .
        in europe average sales margins decreased reflecting lower average sales price realizations and an unfavorable mix .
        input costs were lower in europe , primarily for wood and energy , but were higher in russia , primarily for wood .
        looking forward to the first quarter of 2016 , compared with the fourth quarter of 2015 , sales volumes are expected to be stable .
        average sales price realizations are expected to be slightly higher in both russia and europe .
        input costs are expected to be flat , while operating costs are expected to increase .
        asian consumer packaging the company sold its 55% ( 55 % ) equity share in the ip-sun jv in october 2015 .
        net sales and operating profits presented below include results through september 30 , 2015 .
        net sales were $ 682 million in 2015 compared with $ 1.0 billion in 2014 and $ 1.1 billion in 2013 .
        operating profits in 2015 were a loss of $ 193 million ( a loss of $ 19 million excluding goodwill and other asset impairment costs ) compared with losses of $ 5 million in 2014 and $ 2 million in 2013 .
        """
    )

    total_sales_2015 = extract_total_sales_2015(scenario_text)
    na_sales_2015 = extract_na_sales_2015(scenario_text)

    answer = compute_percentage(na_sales_2015, total_sales_2015)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()