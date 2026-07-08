import argparse
import re
import textwrap


def extract_contribution_values(text: str):
    """Return contribution expense values for 2006 and 2005 as floats.
    The sentence we need begins with the wording
    "total contribution expense under this plan".

    We capture the *three* dollar-amounts (in millions) that appear in this
    sentence – they are stated in the order 2007, 2006, 2005.  We then return
    the 2006 and 2005 values.
    """

    # Build a robust, very specific pattern that looks for three dollar amounts
    # (expressed in millions) that appear **after** the key introductory phrase
    # "total contribution expense under this plan".  We do *not* rely on the
    # exact wording after that; we merely require that three "$ <number>
    # million" tokens occur within the next ~150 characters.  Using a bounded
    # length keeps us from accidentally catching other, unrelated numbers in
    # the disclosure.
    intro_pat = re.compile(
        r"total contribution expense under this plan"  # anchor phrase
        r"(?P<body>.{0,150}?)"                        # up to 150 arbitrary chars
        r"respectively",                              # the conventional tail
        re.IGNORECASE | re.DOTALL,
    )

    m = intro_pat.search(text)
    if not m:
        raise ValueError(
            "Could not locate the contribution-expense sentence in the given disclosure text."
        )

    body = m.group("body")

    # Extract *all* "$ <num> million" occurrences inside the body.
    amounts = re.findall(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*million", body, flags=re.IGNORECASE)
    if len(amounts) < 3:
        raise ValueError(
            "Expected to find at least three dollar-amounts (millions) in the contribution-expense sentence."
        )

    # The first amount corresponds to 2007, the second to 2006, the third to 2005.
    value_2006 = float(amounts[1])
    value_2005 = float(amounts[2])
    return value_2006, value_2005


def compute_percentage_change(new: float, old: float) -> str:
    """Compute the percentage change from *old* to *new* and round to the nearest integer."""
    pct_change = (new - old) / old * 100.0
    return f"{round(pct_change):.0f}%"  # ensures e.g. 9.6 => "10%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the % change in 401(k) contribution expense between 2005 and 2006"
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # Embed the narrative text exactly as supplied in the scenario description.
    scenario_text = textwrap.dedent(
        """
        prior to its adoption of sfas no .
        123 ( r ) , the company recorded compensation expense for restricted stock awards on a straight-line basis over their vesting period .
        if an employee forfeited the award prior to vesting , the company reversed out the previously expensed amounts in the period of forfeiture .
        as required upon adoption of sfas no .
        123 ( r ) , the company must base its accruals of compensation expense on the estimated number of awards for which the requisite service period is expected to be rendered .
        actual forfeitures are no longer recorded in the period of forfeiture .
        in 2005 , the company recorded a pre-tax credit of $ 2.8 million in cumulative effect of accounting change , that represents the amount by which compensation expense would have been reduced in periods prior to adoption of sfas no .
        123 ( r ) for restricted stock awards outstanding on july 1 , 2005 that are anticipated to be forfeited .
        a summary of non-vested restricted stock award and restricted stock unit activity is presented below : shares ( in thousands ) weighted- average date fair .
        
        ----
        Table:
        
        ||shares ( in thousands )|weighted- average grant date fair value|
        |-|-|-|
        |non-vested at december 31 2006:|2878|$ 13.01|
        |issued|830|$ 22.85|
        |released ( vested )|-514 ( 514 )|$ 15.93|
        |canceled|-1197 ( 1197 )|$ 13.75|
        |non-vested at december 31 2007:|1997|$ 15.91|
        ----
        
        as of december 31 , 2007 , there was $ 15.3 million of total unrecognized compensation cost related to non-vested awards .
        this cost is expected to be recognized over a weighted-average period of 1.6 years .
        the total fair value of restricted shares and restricted stock units vested was $ 11.0 million , $ 7.5 million and $ 4.1 million for the years ended december 31 , 2007 , 2006 and 2005 , respectively .
        employee stock purchase plan the shareholders of the company previously approved the 2002 employee stock purchase plan ( 201c2002 purchase plan 201d ) , and reserved 5000000 shares of common stock for sale to employees at a price no less than 85% ( 85 % ) of the lower of the fair market value of the common stock at the beginning of the one-year offering period or the end of each of the six-month purchase periods .
        under sfas no .
        123 ( r ) , the 2002 purchase plan was considered compensatory .
        effective august 1 , 2005 , the company changed the terms of its purchase plan to reduce the discount to 5% ( 5 % ) and discontinued the look-back provision .
        as a result , the purchase plan was not compensatory beginning august 1 , 2005 .
        for the year ended december 31 , 2005 , the company recorded $ 0.4 million in compensation expense for its employee stock purchase plan for the period in which the 2002 plan was considered compensatory until the terms were changed august 1 , 2005 .
        at december 31 , 2007 , 757123 shares were available for purchase under the 2002 purchase plan .
        401 ( k ) plan the company has a 401 ( k ) salary deferral program for eligible employees who have met certain service requirements .
        the company matches certain employee contributions ; additional contributions to this plan are at the discretion of the company .
        total contribution expense under this plan was $ 5.7 million , $ 5.7 million and $ 5.2 million for the years ended december 31 , 2007 , 2006 and 2005 , respectively. .
        """
    )

    value_2006, value_2005 = extract_contribution_values(scenario_text)
    answer = compute_percentage_change(value_2006, value_2005)

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
