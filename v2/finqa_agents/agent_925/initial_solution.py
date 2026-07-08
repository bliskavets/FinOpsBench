import argparse, re, textwrap

def extract_numbers(text):
    # Find the phrase containing both cost and fair value numbers
    pattern = re.compile(r"\$\s*([\d\.]+)\s*million\s*at\s*cost[^\$]*\$\s*([\d\.]+)\s*million\s*at\s*fair\s*value", re.IGNORECASE | re.DOTALL)
    m = pattern.search(text)
    if not m:
        raise ValueError("Could not locate cost and fair value amounts in text")
    cost = float(m.group(1))
    fair = float(m.group(2))
    return cost, fair


def calculate_percentage_change(cost, fair):
    # percentage change from cost to fair value: (fair - cost)/cost * 100
    change = (fair - cost) / cost * 100
    # Round to one decimal as shown in the expected answer
    return round(change, 1)


SCENARIO_DESCRIPTION = textwrap.dedent("""
    the contractual maturities of held-to-maturity securities as of january 30 , 2009 were in excess of three years and were $ 31.4 million at cost and $ 28.9 million at fair value , respectively .
    for the successor year ended january 30 , 2009 and period ended february 1 , 2008 , and the predecessor period ended july 6 , 2007 and year ended february 2 , 2007 , gross realized gains and losses on the sales of available-for-sale securities were not material .
    the cost of securities sold is based upon the specific identification method .
    merchandise inventories inventories are stated at the lower of cost or market with cost determined using the retail last-in , first-out ( 201clifo 201d ) method .
    under the company 2019s retail inventory method ( 201crim 201d ) , the calculation of gross profit and the resulting valuation of inventories at cost are computed by applying a calculated cost-to-retail inventory ratio to the retail value of sales at a department level .
    costs directly associated with warehousing and distribution are capitalized into inventory .
    the excess of current cost over lifo cost was approximately $ 50.0 million at january 30 , 2009 and $ 6.1 million at february 1 , 2008 .
    current cost is determined using the retail first-in , first-out method .
    the company 2019s lifo reserves were adjusted to zero at july 6 , 2007 as a result of the merger .
    the successor recorded lifo provisions of $ 43.9 million and $ 6.1 million during 2008 and 2007 , respectively .
    the predecessor recorded a lifo credit of $ 1.5 million in 2006 .
    in 2008 , the increased commodity cost pressures mainly related to food and pet products which have been driven by fruit and vegetable prices and rising freight costs .
    increases in petroleum , resin , metals , pulp and other raw material commodity driven costs also resulted in multiple product cost increases .
    the company intends to address these commodity cost increases through negotiations with its vendors and by increasing retail prices as necessary .
    on a quarterly basis , the company estimates the annual impact of commodity cost fluctuations based upon the best available information at that point in time .
    store pre-opening costs pre-opening costs related to new store openings and the construction periods are expensed as incurred .
    property and equipment property and equipment are recorded at cost .
    the company provides for depreciation and amortization on a straight-line basis over the following estimated useful lives: .
""")


def main(output_path):
    cost, fair = extract_numbers(SCENARIO_DESCRIPTION)
    pct_change = calculate_percentage_change(cost, fair)
    answer = f"{pct_change:.1f}%"
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()
    main(args.output)