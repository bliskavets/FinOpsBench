import argparse, re, textwrap, sys

def extract_participations_change(text: str) -> float:
    """Extracts the participations / assignments / syndications amounts for
    2007 and 2006 and returns their difference (2007 - 2006) in billions.
    We assume the amounts are mentioned with the words `net of $` for 2007 and
    `comparable amount` for 2006 as in the given scenario description.
    """
    # Normalise white-spaces to make regex life easier
    cleaned = re.sub(r"\s+", " ", text.lower())

    # 2007 amount – look for the phrase `net of $ X billion`
    m_2007 = re.search(r"net of \$\s*([0-9]+(?:\.[0-9]+)?)\s*billion", cleaned)
    if not m_2007:
        raise ValueError("Could not locate 2007 participations amount in text.")
    amt_2007 = float(m_2007.group(1))

    # 2006 amount – look for the phrase `comparable amount ... was $ X billion`
    m_2006 = re.search(r"comparable amount [^$]*?\$\s*([0-9]+(?:\.[0-9]+)?)\s*billion", cleaned)
    if not m_2006:
        raise ValueError("Could not locate 2006 participations amount in text.")
    amt_2006 = float(m_2006.group(1))

    return round(amt_2007 - amt_2006, 1)  # keep one decimal as in the answer


def main():
    parser = argparse.ArgumentParser(description="Compute change in commercial commitments net of participations between 2007 and 2006.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # The scenario description as provided (table omitted – not needed here)
    scenario_text = textwrap.dedent(
        """
        commitments to extend credit represent arrangements to lend funds subject to specified contractual conditions .
        at december 31 , 2007 , commercial commitments are reported net of $ 8.9 billion of participations , assignments and syndications , primarily to financial services companies .
        the comparable amount at december 31 , 2006 was $ 8.3 billion .
        commitments generally have fixed expiration dates , may require payment of a fee , and contain termination clauses in the event the customer 2019s credit quality deteriorates .
        based on our historical experience , most commitments expire unfunded , and therefore cash requirements are substantially less than the total commitment .
        consumer home equity lines of credit accounted for 80% ( 80 % ) of consumer unfunded credit commitments .
        unfunded credit commitments related to market street totaled $ 8.8 billion at december 31 , 2007 and $ 5.6 billion at december 31 , 2006 and are included in the preceding table primarily within the 201ccommercial 201d and 201cconsumer 201d categories .
        note 24 commitments and guarantees includes information regarding standby letters of credit and bankers 2019 acceptances .
        at december 31 , 2007 , the largest industry concentration was for general medical and surgical hospitals , which accounted for approximately 5% ( 5 % ) of the total letters of credit and bankers 2019 acceptances .
        at december 31 , 2007 , we pledged $ 1.6 billion of loans to the federal reserve bank ( 201cfrb 201d ) and $ 33.5 billion of loans to the federal home loan bank ( 201cfhlb 201d ) as collateral for the contingent ability to borrow , if necessary .
        certain directors and executive officers of pnc and its subsidiaries , as well as certain affiliated companies of these directors and officers , were customers of and had loans with subsidiary banks in the ordinary course of business .
        all such loans were on substantially the same terms , including interest rates and collateral , as those prevailing at the time for comparable transactions with other customers and did not involve more than a normal risk of collectibility or present other unfavorable features .
        the aggregate principal amounts of these loans were $ 13 million at december 31 , 2007 and $ 18 million at december 31 , 2006 .
        during 2007 , new loans of $ 48 million were funded and repayments totaled $ 53 million. .
        """
    )

    change_billions = extract_participations_change(scenario_text)
    answer_str = str(change_billions)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
