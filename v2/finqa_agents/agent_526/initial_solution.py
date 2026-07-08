import argparse
import re
import textwrap

def extract_numbers(text: str):
    """Return the two dollar amounts (in millions) that appear in the row
    headed *asset retirement obligations as of december 31*.

    The source text is noisy (table-markdown pipes, extra punctuation, etc.).
    We therefore scan **line-by-line**, look for the identifying phrase and
    then grab every number that is preceded by a dollar sign in that line.
    The row of interest looks like::

        |asset retirement obligations as of december 31 ( b )|$ 965|$ 1134|

    so the two numbers we need are 965 and 1134.
    """
    target_phrase = "asset retirement obligations as of december 31"

    for raw_line in text.splitlines():
        line = raw_line.lower()
        if target_phrase in line:
            # grab all integers that follow a dollar sign on *that* line
            nums = re.findall(r"\$\s*([0-9]+)", line)
            if len(nums) >= 2:
                first, second = int(nums[0]), int(nums[1])
                return first, second
    raise ValueError("Could not locate the required dollar amounts in text")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    # Embed the scenario (including the markdown table) exactly as provided.
    scenario = textwrap.dedent(
        """
        marathon oil corporation notes to consolidated financial statements ( f ) this sale-leaseback financing arrangement relates to a lease of a slab caster at united states steel 2019s fairfield works facility in alabama .
        we are the primary obligor under this lease .
        under the financial matters agreement , united states steel has assumed responsibility for all obligations under this lease .
        this lease is an amortizing financing with a final maturity of 2012 , subject to additional extensions .
        ( g ) this obligation relates to a lease of equipment at united states steel 2019s clairton works cokemaking facility in pennsylvania .
        we are the primary obligor under this lease .
        under the financial matters agreement , united states steel has assumed responsibility for all obligations under this lease .
        this lease is an amortizing financing with a final maturity of 2012 .
        ( h ) marathon oil canada corporation had an 805 million canadian dollar revolving term credit facility which was secured by substantially all of marathon oil canada corporation 2019s assets and included certain financial covenants , including leverage and interest coverage ratios .
        in february 2008 , the outstanding balance was repaid and the facility was terminated .
        ( i ) these notes are senior secured notes of marathon oil canada corporation .
        the notes were secured by substantially all of marathon oil canada corporation 2019s assets .
        in january 2008 , we provided a full and unconditional guarantee covering the payment of all principal and interest due under the senior notes .
        ( j ) these obligations as of december 31 , 2008 include $ 126 million related to assets under construction at that date for which capital leases or sale-leaseback financings will commence upon completion of construction .
        the amounts currently reported are based upon the percent of construction completed as of december 31 , 2008 and therefore do not reflect future minimum lease obligations of $ 209 million .
        ( k ) payments of long-term debt for the years 2009 2013 2013 are $ 99 million , $ 98 million , $ 257 million , $ 1487 million and $ 279 million .
        of these amounts , payments assumed by united states steel are $ 15 million , $ 17 million , $ 161 million , $ 19 million and zero .
        ( l ) in the event of a change in control , as defined in the related agreements , debt obligations totaling $ 669 million at december 31 , 2008 , may be declared immediately due and payable .
        ( m ) see note 17 for information on interest rate swaps .
        on february 17 , 2009 , we issued $ 700 million aggregate principal amount of senior notes bearing interest at 6.5 percent with a maturity date of february 15 , 2014 and $ 800 million aggregate principal amount of senior notes bearing interest at 7.5 percent with a maturity date of february 15 , 2019 .
        interest on both issues is payable semi- annually beginning august 15 , 2009 .
        21 .
        asset retirement obligations the following summarizes the changes in asset retirement obligations : ( in millions ) 2008 2007 .

        |( in millions )|2008|2007|
        |-|-|-|
        |asset retirement obligations as of january 1|$ 1134|$ 1044|
        |liabilities incurred including acquisitions|30|60|
        |liabilities settled|-94 ( 94 )|-10 ( 10 )|
        |accretion expense ( included in depreciation depletion and amortization )|66|61|
        |revisions to previous estimates|24|-17 ( 17 )|
        |held for sale ( a )|-195 ( 195 )|2013|
        |deconsolidation of egholdings|2013|-4 ( 4 )|
        |asset retirement obligations as of december 31 ( b )|$ 965|$ 1134|
        """
    )

    first, second = extract_numbers(scenario)
    total = first + second  # 965 + 1134 = 2099

    with open(args.output, "w") as f:
        f.write(str(total))


if __name__ == "__main__":
    main()
