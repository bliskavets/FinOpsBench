import argparse
import re
import textwrap

# ---------------------------------------------------------------------------
# Helper-functions
# ---------------------------------------------------------------------------

def fetch_value(pattern: str, text: str) -> float:
    """Look for *the first* capture group produced by *pattern* and return it
    as float.  Raises if the pattern cannot be found or the captured value
    cannot be converted to *float*.
    """
    m = re.search(pattern, text, flags=re.I | re.M)
    if not m:
        raise ValueError(f"Pattern not found: {pattern}")
    val_txt = (
        m.group(1)
        .replace("$", "")
        .replace(",", "")
        .strip()
    )
    return float(val_txt)


# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # NOTE:  The agent will *not* use this file.  For step-1 we are allowed to
    # keep the scenario text inline so the script can be executed and produce
    # the reference answer.
    scenario = textwrap.dedent(
        """
        entergy louisiana , llc and subsidiaries management 2019s financial discussion and analysis plan to spin off the utility 2019s transmission business see the 201cplan to spin off the utility 2019s transmission business 201d section of entergy corporation and subsidiaries management 2019s financial discussion and analysis for a discussion of this matter , including the planned retirement of debt and preferred securities .
        results of operations net income 2011 compared to 2010 net income increased $ 242.5 million primarily due to a settlement with the irs related to the mark-to-market income tax treatment of power purchase contracts , which resulted in a $ 422 million income tax benefit .
        the net income effect was partially offset by a $ 199 million regulatory charge , which reduced net revenue , because a portion of the benefit will be shared with customers .
        see note 3 to the financial statements for additional discussion of the settlement and benefit sharing .
        2010 compared to 2009 net income decreased slightly by $ 1.4 million primarily due to higher other operation and maintenance expenses , a higher effective income tax rate , and higher interest expense , almost entirely offset by higher net revenue .
        net revenue 2011 compared to 2010 net revenue consists of operating revenues net of : 1 ) fuel , fuel-related expenses , and gas purchased for resale , 2 ) purchased power expenses , and 3 ) other regulatory charges ( credits ) .
        following is an analysis of the change in net revenue comparing 2011 to 2010 .
        amount ( in millions ) .

        ----
        Table:

        ||amount ( in millions )|
        |-|-|
        |2010 net revenue|$ 1043.7|
        |mark-to-market tax settlement sharing|-195.9 ( 195.9 )|
        |retail electric price|32.5|
        |volume/weather|11.6|
        |other|-5.7 ( 5.7 )|
        |2011 net revenue|$ 886.2|
        ----
        the mark-to-market tax settlement sharing variance results from a regulatory charge because a portion of the benefits of a settlement with the irs related to the mark-to-market income tax treatment of power purchase contracts will be shared with customers , slightly offset by the amortization of a portion of that charge beginning in october 2011 .
        see notes 3 and 8 to the financial statements for additional discussion of the settlement and benefit sharing .
        the retail electric price variance is primarily due to a formula rate plan increase effective may 2011 .
        see note 2 to the financial statements for discussion of the formula rate plan increase. .
        """
    )

    # ---------------------------------------------------------------------
    # 1️⃣  Grab the needed numeric inputs from *text* (no hard-coding!)
    # ---------------------------------------------------------------------

    # a)  Net-revenue lines from the markdown-styled table
    net_rev_2010 = fetch_value(r"\|\s*2010 net revenue\s*\|\s*\$?\s*([0-9]+(?:\.[0-9]+)?)", scenario)
    net_rev_2011 = fetch_value(r"\|\s*2011 net revenue\s*\|\s*\$?\s*([0-9]+(?:\.[0-9]+)?)", scenario)

    # b)  Net-income delta sentence (increase / decrease $ XYZ million)
    #     Capture the numeric part and apply sign based on the verb.
    m_delta = re.search(
        r"net income\s+(increased|decreased)\s+\$\s*([0-9]+(?:\.[0-9]+)?)",
        scenario,
        flags=re.I,
    )
    if not m_delta:
        raise ValueError("Could not locate the net-income delta sentence")
    sign = 1 if m_delta.group(1).lower() == "increased" else -1
    delta_net_income = sign * float(m_delta.group(2))  # already in millions

    # ---------------------------------------------------------------------
    # 2️⃣  Compute *change in percentage points* of net-income margin.
    # ---------------------------------------------------------------------
    # We treat the change in margin as    (Delta NI) / (Net Rev 2011) * 100
    # This is the usual approximation when the base year net-income figure is
    # unknown but delta NI is provided (first-order effect).
    change_pp = round((delta_net_income / net_rev_2011) * 100, 1)

    # ---------------------------------------------------------------------
    # 3️⃣  Persist result
    # ---------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(str(change_pp))


if __name__ == "__main__":
    main()