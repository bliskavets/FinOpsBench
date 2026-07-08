import argparse
import re
import textwrap


def extract_advertising_costs(text: str):
    """Return list of the three yearly advertising cost figures (ints).

    Strategy:
    1.  Split the blob into sentences (by '.')
    2.  Keep the sentences that contain the phrase ``advertising costs`` (case-insensitive).
    3.  From those sentences pick the first one that contains **at least three** dollar-amount
        numbers – that will be the one that states the yearly totals.
    4.  Extract the first three dollar numbers and convert them to integers.
    """

    # 1️⃣  Very light sentence splitter – the disclosure text uses periods as sentence terminators.
    sentences = [s.strip() for s in text.split('.') if s.strip()]

    candidate_sentence = None
    for s in sentences:
        lower = s.lower()
        if 'advertising costs' in lower:
            # grab the first sentence that contains at least three "$ nnn" patterns → the totals line
            if len(re.findall(r"\$\s*([0-9]+)", s)) >= 3:
                candidate_sentence = s
                break

    if candidate_sentence is None:
        raise ValueError("Could not locate the advertising-cost totals sentence in the text.")

    # 2️⃣  Pull the numbers
    numbers = re.findall(r"\$\s*([0-9]+)", candidate_sentence)
    # ensure we have at least three numbers
    if len(numbers) < 3:
        raise ValueError("Found the sentence but it does not contain 3 dollar figures: " + candidate_sentence)

    # Convert and keep the first three
    return [int(n) for n in numbers[:3]]


def round_to_nearest_25(value: float) -> int:
    """Round ``value`` to the nearest multiple of 25 (millions)."""
    lower = 25 * (value // 25)
    upper = lower + 25
    # Pick the closer one; tie → upper (normal 0.5-up rounding)
    if abs(value - lower) <= abs(value - upper):
        return int(lower)
    else:
        return int(upper)


def compute_average_advertising_cost(text: str) -> int:
    costs = extract_advertising_costs(text)
    avg = sum(costs) / len(costs)
    return round_to_nearest_25(avg)


def main():
    parser = argparse.ArgumentParser(description="Extract average advertising cost and save the answer.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # The scenario description (only the narrative – no tabular numbers that the agent will *not* see)
    scenario_text = textwrap.dedent(
        """
        38 2015 ppg annual report and form 10-k notes to the consolidated financial statements 1 .
        summary of significant accounting policies principles of consolidation the accompanying consolidated financial statements include the accounts of ppg industries , inc .
        ( 201cppg 201d or the 201ccompany 201d ) and all subsidiaries , both u.s .
        and non-u.s. , that it controls .
        ppg owns more than 50% ( 50 % ) of the voting stock of most of the subsidiaries that it controls .
        for those consolidated subsidiaries in which the company 2019s ownership is less than 100% ( 100 % ) , the outside shareholders 2019 interests are shown as noncontrolling interests .
        investments in companies in which ppg owns 20% ( 20 % ) to 50% ( 50 % ) of the voting stock and has the ability to exercise significant influence over operating and financial policies of the investee are accounted for using the equity method of accounting .
        as a result , ppg 2019s share of the earnings or losses of such equity affiliates is included in the accompanying consolidated statement of income and ppg 2019s share of these companies 2019 shareholders 2019 equity is included in 201cinvestments 201d in the accompanying consolidated balance sheet .
        transactions between ppg and its subsidiaries are eliminated in consolidation .
        use of estimates in the preparation of financial statements the preparation of financial statements in conformity with u.s .
        generally accepted accounting principles requires management to make estimates and assumptions that affect the reported amounts of assets and liabilities and the disclosure of contingent assets and liabilities at the date of the financial statements , as well as the reported amounts of income and expenses during the reporting period .
        such estimates also include the fair value of assets acquired and liabilities assumed resulting from the allocation of the purchase price related to business combinations consummated .
        actual outcomes could differ from those estimates .
        revenue recognition the company recognizes revenue when the earnings process is complete .
        revenue from sales is recognized by all operating segments when goods are shipped and title to inventory and risk of loss passes to the customer or when services have been rendered .
        shipping and handling costs amounts billed to customers for shipping and handling are reported in 201cnet sales 201d in the accompanying consolidated statement of income .
        shipping and handling costs incurred by the company for the delivery of goods to customers are included in 201ccost of sales , exclusive of depreciation and amortization 201d in the accompanying consolidated statement of income .
        selling , general and administrative costs amounts presented as 201cselling , general and administrative 201d in the accompanying consolidated statement of income are comprised of selling , customer service , distribution and advertising costs , as well as the costs of providing corporate- wide functional support in such areas as finance , law , human resources and planning .
        distribution costs pertain to the movement and storage of finished goods inventory at company- owned and leased warehouses , terminals and other distribution facilities .
        advertising costs advertising costs are expensed as incurred and totaled $ 324 million , $ 297 million and $ 235 million in 2015 , 2014 and 2013 , respectively .
        research and development research and development costs , which consist primarily of employee related costs , are charged to expense as incurred. .
        """
    )

    answer = compute_average_advertising_cost(scenario_text)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
