import re
import argparse

def extract_numbers(text: str):
    """Extract the total increase and the construction expenditure increase
    from the scenario description using regex.
    Returns (total_increase_mln, construction_increase_mln) as floats.
    """
    # Regex that tries to capture patterns like:
    # "increase of $ 88.1 million in net cash used in investing activities in 2003 compared to 2002 was primarily due to an increase in construction expenditures of $ 57.4 million"
    pattern = re.compile(
        r"increase of \$\s*([\d\.]+)\s*million[^.]*?due to an increase in construction expenditures of \$\s*([\d\.]+)\s*million",
        re.IGNORECASE | re.DOTALL,
    )

    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate the required numeric values in the provided text.")

    total_increase = float(match.group(1))
    construction_increase = float(match.group(2))
    return total_increase, construction_increase


def compute_percentage(total: float, part: float) -> float:
    """Return percentage of part over total rounded to one decimal place."""
    if total == 0:
        raise ZeroDivisionError("Total increase is zero, cannot compute percentage.")
    return round((part / total) * 100, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute the requested percentage from the scenario description.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Full scenario text taken from the prompt
    scenario_text = """
    entergy arkansas , inc .
    management's financial discussion and analysis operating activities cash flow from operations increased $ 8.8 million in 2004 compared to 2003 primarily due to income tax benefits received in 2004 , and increased recovery of deferred fuel costs .
    this increase was substantially offset by money pool activity .
    in 2003 , the domestic utility companies and system energy filed , with the irs , a change in tax accounting method notification for their respective calculations of cost of goods sold .
    the adjustment implemented a simplified method of allocation of overhead to the production of electricity , which is provided under the irs capitalization regulations .
    the cumulative adjustment placing these companies on the new methodology resulted in a $ 1.171 billion deduction for entergy arkansas on entergy's 2003 income tax return .
    there was no cash benefit from the method change in 2003 .
    in 2004 , entergy arkansas realized $ 173 million in cash tax benefit from the method change .
    this tax accounting method change is an issue across the utility industry and will likely be challenged by the irs on audit .
    as of december 31 , 2004 , entergy arkansas has a net operating loss ( nol ) carryforward for tax purposes of $ 766.9 million , principally resulting from the change in tax accounting method related to cost of goods sold .
    if the tax accounting method change is sustained , entergy arkansas expects to utilize the nol carryforward through 2006 .
    cash flow from operations increased $ 80.1 million in 2003 compared to 2002 primarily due to income taxes paid of $ 2.2 million in 2003 compared to income taxes paid of $ 83.9 million in 2002 , and money pool activity .
    this increase was partially offset by decreased recovery of deferred fuel costs in 2003 .
    entergy arkansas' receivables from or ( payables to ) the money pool were as follows as of december 31 for each of the following years: .

    money pool activity used $ 92.7 million of entergy arkansas' operating cash flow in 2004 , provided $ 73.4 million in 2003 , and provided $ 19.5 million in 2002 .
    see note 4 to the domestic utility companies and system energy financial statements for a description of the money pool .
    investing activities the decrease of $ 68.1 million in net cash used in investing activities in 2004 compared to 2003 was primarily due to a decrease in construction expenditures resulting from less transmission upgrade work requested by merchant generators in 2004 combined with lower spending on customer support projects in 2004 .
    the increase of $ 88.1 million in net cash used in investing activities in 2003 compared to 2002 was primarily due to an increase in construction expenditures of $ 57.4 million and the maturity of $ 38.4 million of other temporary investments in the first quarter of 2002 .
    construction expenditures increased in 2003 primarily due to the following : 2022 a ferc ruling that shifted responsibility for transmission upgrade work performed for independent power producers to entergy arkansas ; and 2022 the ano 1 steam generator , reactor vessel head , and transformer replacement project .
    financing activities the decrease of $ 90.7 million in net cash used in financing activities in 2004 compared to 2003 was primarily due to the net redemption of $ 2.4 million of long-term debt in 2004 compared to $ 109.3 million in 2003 , partially offset by the payment of $ 16.2 million more in common stock dividends during the same period. .
    """

    total, construction = extract_numbers(scenario_text)
    percentage = compute_percentage(total, construction)
    answer = f"{percentage}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
