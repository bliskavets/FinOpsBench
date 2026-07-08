import re
import argparse

def extract_2006_expenses(text: str) -> float:
    """Return the 2006 personal injury annual expenses in millions."""
    # e.g. "annual expenses for personal injury-related events were $ 240 million in 2006"
    pattern = re.compile(r"annual expenses[^\$]*\$\s*([0-9]+)\s*million[^0-9]*2006", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find 2006 annual expenses in text")
    return float(match.group(1))


def extract_2006_accrued_liabilities(text: str) -> float:
    """Return the accrued liabilities as of 12/31/2006 in millions."""
    # The sentence structure: "As of december 31 , 2006 and 2005 , we had accrued liabilities of $ 631 million and $ 619 million ..."
    # We'll first localize the portion mentioning "december 31 , 2006" and then capture first "$ <number> million"
    # This ensures we pick the 2006 number.
    window_pattern = re.compile(r"december\s*31\s*,?\s*2006[^.]*\.?", re.IGNORECASE)
    window_match = window_pattern.search(text)
    if not window_match:
        raise ValueError("Could not locate the 2006 accrued liabilities sentence")

    sentence = text[window_match.start(): window_match.end()]
    num_pattern = re.compile(r"\$\s*([0-9]+)\s*million", re.IGNORECASE)
    num_match = num_pattern.search(sentence)
    if not num_match:
        # Fallback: search the entire text for the pattern preceding "future personal injury costs"
        fallback_pattern = re.compile(r"accrued liabilities of \$\s*([0-9]+)\s*million[^.]*future personal injury", re.IGNORECASE)
        fallback_match = fallback_pattern.search(text)
        if not fallback_match:
            raise ValueError("Could not extract accrued liabilities number for 2006")
        return float(fallback_match.group(1))
    return float(num_match.group(1))


def compute_ratio(liabilities: float, expenses: float) -> float:
    return liabilities / expenses


def main():
    parser = argparse.ArgumentParser(description="Compute ratio of accrued liabilities to actual expenses for 2006.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Scenario description (excerpt containing relevant information). In a real system this might be read from a file.
    scenario_text = """
    potentially responsible parties , and existing technology , laws , and regulations .
    the ultimate liability for remediation is difficult to determine because of the number of potentially responsible parties involved , site- specific cost sharing arrangements with other potentially responsible parties , the degree of contamination by various wastes , the scarcity and quality of volumetric data related to many of the sites , and the speculative nature of remediation costs .
    current obligations are not expected to have a material adverse effect on our consolidated results of operations , financial condition , or liquidity .
    personal injury 2013 the cost of personal injuries to employees and others related to our activities is charged to expense based on estimates of the ultimate cost and number of incidents each year .
    we use third-party actuaries to assist us with measuring the expense and liability , including unasserted claims .
    the federal employers 2019 liability act ( fela ) governs compensation for work-related accidents .
    under fela , damages are assessed based on a finding of fault through litigation or out-of-court settlements .
    we offer a comprehensive variety of services and rehabilitation programs for employees who are injured at work .
    annual expenses for personal injury-related events were $ 240 million in 2006 , $ 247 million in 2005 , and $ 288 million in 2004 .
    as of december 31 , 2006 and 2005 , we had accrued liabilities of $ 631 million and $ 619 million for future personal injury costs , respectively , of which $ 233 million and $ 274 million was recorded in current liabilities as accrued casualty costs , respectively .
    our personal injury liability is discounted to present value using applicable u.s .
    treasury rates .
    """

    expenses_2006 = extract_2006_expenses(scenario_text)
    liabilities_2006 = extract_2006_accrued_liabilities(scenario_text)
    ratio = compute_ratio(liabilities_2006, expenses_2006)

    # Round to 2 decimal places as appears in the expected answer
    answer = f"{ratio:.2f}"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()