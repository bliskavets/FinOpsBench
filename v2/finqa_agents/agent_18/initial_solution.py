import argparse
import re
import sys


def word_to_number(word: str) -> int:
    """Convert a small number written in words to its integer representation.
    Supports zero through twenty plus multiples of ten up to ninety.
    """
    mapping = {
        "zero": 0,
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
        "six": 6,
        "seven": 7,
        "eight": 8,
        "nine": 9,
        "ten": 10,
        "eleven": 11,
        "twelve": 12,
        "thirteen": 13,
        "fourteen": 14,
        "fifteen": 15,
        "sixteen": 16,
        "seventeen": 17,
        "eighteen": 18,
        "nineteen": 19,
        "twenty": 20,
        "thirty": 30,
        "forty": 40,
        "fifty": 50,
        "sixty": 60,
        "seventy": 70,
        "eighty": 80,
        "ninety": 90,
    }
    return mapping.get(word.lower(), None)


def extract_numbers(text: str):
    """Extract the number of owned and leased facilities from the scenario text."""
    # Attempt to locate the sentence containing the ownership information
    # Example sentence: "we own 80 and lease three of these facilities ."
    own_pattern = re.search(r"we\s+own\s+(\d+|[a-zA-Z-]+)\s+and\s+lease\s+(\d+|[a-zA-Z-]+)\s+of\s+these\s+facilities", text, re.IGNORECASE)

    if not own_pattern:
        raise ValueError("Could not find ownership information in the provided text.")

    own_raw, lease_raw = own_pattern.groups()

    # Convert owned value
    owned = int(own_raw) if own_raw.isdigit() else word_to_number(own_raw)
    if owned is None:
        raise ValueError(f"Unable to interpret owned value: {own_raw}")

    # Convert leased value
    leased = int(lease_raw) if lease_raw.isdigit() else word_to_number(lease_raw)
    if leased is None:
        raise ValueError(f"Unable to interpret leased value: {lease_raw}")

    return owned, leased


def calculate_leased_percentage(owned: int, leased: int) -> float:
    total = owned + leased
    if total == 0:
        raise ValueError("Total number of facilities is zero, cannot compute percentage.")
    return (leased / total) * 100


def main():
    parser = argparse.ArgumentParser(description="Calculate the percentage of leased facilities from scenario text.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Scenario description (without the tabular data)
    scenario_text = (
        "while we have remediated the previously-identified material weakness in our internal control over financial reporting , we may identify other material weaknesses in the future .\n"
        "in november 2017 , we restated our consolidated financial statements for the quarters ended april 1 , 2017 and july 1 , 2017 in order to correctly classify cash receipts from the payments on sold receivables ( which are cash receipts on the underlying trade receivables that have already been securitized ) to cash provided by investing activities ( from cash provided by operating activities ) within our condensed consolidated statements of cash flows .\n"
        "in connection with these restatements , management identified a material weakness in our internal control over financial reporting related to the misapplication of accounting standards update 2016-15 .\n"
        "specifically , we did not maintain effective controls over the adoption of new accounting standards , including communication with the appropriate individuals in coming to our conclusions on the application of new accounting standards .\n"
        "as a result of this material weakness , our management concluded that we did not maintain effective internal control over financial reporting as of april 1 , 2017 and july 1 , 2017 .\n"
        "while we have remediated the material weakness and our management has determined that our disclosure controls and procedures were effective as of december 30 , 2017 , there can be no assurance that our controls will remain adequate .\n"
        "the effectiveness of our internal control over financial reporting is subject to various inherent limitations , including judgments used in decision-making , the nature and complexity of the transactions we undertake , assumptions about the likelihood of future events , the soundness of our systems , cost limitations , and other limitations .\n"
        "if other material weaknesses or significant deficiencies in our internal control are discovered or occur in the future or we otherwise must restate our financial statements , it could materially and adversely affect our business and results of operations or financial condition , restrict our ability to access the capital markets , require us to expend significant resources to correct the weaknesses or deficiencies , subject us to fines , penalties , investigations or judgments , harm our reputation , or otherwise cause a decline in investor confidence .\n"
        "item 1b .\n"
        "unresolved staff comments .\n"
        "item 2 .\n"
        "properties .\n"
        "our corporate co-headquarters are located in pittsburgh , pennsylvania and chicago , illinois .\n"
        "our co-headquarters are leased and house certain executive offices , our u.s .\n"
        "business units , and our administrative , finance , legal , and human resource functions .\n"
        "we maintain additional owned and leased offices throughout the regions in which we operate .\n"
        "we manufacture our products in our network of manufacturing and processing facilities located throughout the world .\n"
        "as of december 30 , 2017 , we operated 83 manufacturing and processing facilities .\n"
        "we own 80 and lease three of these facilities .\n"
        "our manufacturing and processing facilities count by segment as of december 30 , 2017 was: .\n"
        "----\n"
        "Table: (omitted in this extraction)\n"
        "----\n"
        "we maintain all of our manufacturing and processing facilities in good condition and believe they are suitable and are adequate for our present needs .\n"
        "we also enter into co-manufacturing arrangements with third parties if we determine it is advantageous to outsource the production of any of our products .\n"
        "item 3 .\n"
        "legal proceedings .\n"
        "we are routinely involved in legal proceedings , claims , and governmental inquiries , inspections or investigations ( 201clegal matters 201d ) arising in the ordinary course of our business .\n"
        "while we cannot predict with certainty the results of legal matters in which we are currently involved or may in the future be involved , we do not expect that the ultimate costs to resolve any of the legal matters that are currently pending will have a material adverse effect on our financial condition or results of operations .\n"
        "item 4 .\n"
        "mine safety disclosures .\n"
        "not applicable. ."
    )

    owned, leased = extract_numbers(scenario_text)
    percent_leased = calculate_leased_percentage(owned, leased)
    answer = f"{percent_leased:.2f}%"

    # Write the result
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()