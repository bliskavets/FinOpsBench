import re
import argparse
from pathlib import Path

# -----------------------------------------------------------------------------
# This script represents a "ground-truth" solution.  It is run only during the
# environment creation phase to make sure that the data contained in the prompt
# is sufficient to mechanically obtain the correct answer.  An agent faced with
# the final environment will NOT have access to the table – it will need to use
# tools instead.  Therefore, this script is allowed to directly parse the
# scenario text contained in the prompt.
# -----------------------------------------------------------------------------

SCENARIO_TEXT = r"""
2022 through the u.s .
attorney 2019s office for the district of maryland , the office of the inspector general ( 201coig 201d ) for the small business administration ( 201csba 201d ) has served a subpoena on pnc requesting documents concerning pnc 2019s relationship with , including sba-guaranteed loans made through , a broker named jade capital investments , llc ( 201cjade 201d ) , as well as information regarding other pnc-originated sba guaranteed loans made to businesses located in the state of maryland , the commonwealth of virginia , and washington , dc .
certain of the jade loans have been identified in an indictment and subsequent superseding indictment charging persons associated with jade with conspiracy to commit bank fraud , substantive violations of the federal bank fraud statute , and money laundering .
pnc is cooperating with the u.s .
attorney 2019s office for the district of maryland .
our practice is to cooperate fully with regulatory and governmental investigations , audits and other inquiries , including those described in this note 23 .
in addition to the proceedings or other matters described above , pnc and persons to whom we may have indemnification obligations , in the normal course of business , are subject to various other pending and threatened legal proceedings in which claims for monetary damages and other relief are asserted .
we do not anticipate , at the present time , that the ultimate aggregate liability , if any , arising out of such other legal proceedings will have a material adverse effect on our financial position .
however , we cannot now determine whether or not any claims asserted against us or others to whom we may have indemnification obligations , whether in the proceedings or other matters described above or otherwise , will have a material adverse effect on our results of operations in any future reporting period , which will depend on , among other things , the amount of the loss resulting from the claim and the amount of income otherwise reported for the reporting period .
see note 24 commitments and guarantees for additional information regarding the visa indemnification and our other obligations to provide indemnification , including to current and former officers , directors , employees and agents of pnc and companies we have acquired .
note 24 commitments and guarantees equity funding and other commitments our unfunded commitments at december 31 , 2013 included private equity investments of $ 164 million .
standby letters of credit we issue standby letters of credit and have risk participations in standby letters of credit issued by other financial institutions , in each case to support obligations of our customers to third parties , such as insurance requirements and the facilitation of transactions involving capital markets product execution .
net outstanding standby letters of credit and internal credit ratings were as follows : table 151 : net outstanding standby letters of credit dollars in billions december 31 december 31 net outstanding standby letters of credit ( a ) $ 10.5 $ 11.5 internal credit ratings ( as a percentage of portfolio ) : .

----
Table:

|dollars in billions|december 31 2013|december 312012|
|-|-|-|
|net outstanding standby letters of credit ( a )|$ 10.5|$ 11.5|
|internal credit ratings ( as a percentage of portfolio ) :|||
|pass ( b )|96% ( 96 % )|95% ( 95 % )|
|below pass ( c )|4% ( 4 % )|5% ( 5 % )|
----

( a ) the amounts above exclude participations in standby letters of credit of $ 3.3 billion and $ 3.2 billion to other financial institutions as of december 31 , 2013 and december 31 , 2012 , respectively .
the amounts above include $ 6.6 billion and $ 7.5 billion which support remarketing programs at december 31 , 2013 and december 31 , 2012 , respectively .
( b ) indicates that expected risk of loss is currently low .
( c ) indicates a higher degree of risk of default .
if the customer fails to meet its financial or performance obligation to the third party under the terms of the contract or there is a need to support a remarketing program , then upon a draw by a beneficiary , subject to the terms of the letter of credit , we would be obligated to make payment to them .
"""

QUESTION = (
    "What was the change in billions in remarketing programs between December 31, 2013 and December 31, 2012?"
)


def extract_amount(year: str) -> float:
    """Extract the dollar amount (in billions) that supports remarketing programs for a given year."""
    # Build a regex that finds e.g. "$ 6.6 billion ... at december 31 , 2013"
    pattern = rf"\$\s*([0-9]+(?:\.[0-9]+)?)\s+billion[^\$]*?december\s+31\s*,?\s*{year}"
    match = re.search(pattern, SCENARIO_TEXT, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find amount for year {year}")
    return float(match.group(1))


def compute_change() -> str:
    amt_2013 = extract_amount("2013")
    amt_2012 = extract_amount("2012")
    change = abs(amt_2013 - amt_2012)  # absolute change as positive number
    # Remove insignificant zeros (e.g., 0.90 -> 0.9)
    if change.is_integer():
        answer = str(int(change))
    else:
        answer = str(change).rstrip("0").rstrip(".")
    return answer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    answer = compute_change()
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
