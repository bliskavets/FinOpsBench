import argparse
import re
from pathlib import Path

# -----------------------------------------------------------------------------
# Scenario description (including narrative text and the table provided).
# In a real setting this would be given as an input.  Here we embed it so that
# the program can "reason" over the text instead of hard-coding the final
# answer.
# -----------------------------------------------------------------------------
SCENARIO_TEXT = """
compared to earlier levels .
the pre-tax non-cash impairments of certain mineral rights and real estate discussed above under the caption fffdland and development impairments fffd are not included in segment income .
liquidity and capital resources on january 29 , 2018 , we announced that a definitive agreement had been signed for us to acquire all of the outstanding shares of kapstone for $ 35.00 per share and the assumption of approximately $ 1.36 billion in net debt , for a total enterprise value of approximately $ 4.9 billion .
in contemplation of the transaction , on march 6 , 2018 , we issued $ 600.0 million aggregate principal amount of 3.75% ( 3.75 % ) senior notes due 2025 and $ 600.0 million aggregate principal amount of 4.0% ( 4.0 % ) senior notes due 2028 in an unregistered offering pursuant to rule 144a and regulation s under the securities act of 1933 , as amended ( the fffdsecurities act fffd ) .
in addition , on march 7 , 2018 , we entered into the delayed draw credit facilities ( as hereinafter defined ) that provide for $ 3.8 billion of senior unsecured term loans .
on november 2 , 2018 , in connection with the closing of the kapstone acquisition , we drew upon the facility in full .
...
----
Table:

|( in millions )|year ended september 30 , 2018|year ended september 30 , 2017|year ended september 30 , 2016|
|-|-|-|-|
|net cash provided by operating activities|$ 2420.9|$ 1900.5|$ 1688.4|
|net cash used for investing activities|$ -1298.9 ( 1298.9 )|$ -1285.8 ( 1285.8 )|$ -1351.4 ( 1351.4 )|
|net cash used for financing activities|$ -755.1 ( 755.1 )|$ -655.4 ( 655.4 )|$ -231.0 ( 231.0 )|
----

net cash provided by operating activities during fiscal 2018 increased $ 520.4 million from fiscal 2017 primarily due to higher cash earnings and lower cash taxes due to the impact of the tax act .
net cash provided by operating activities during fiscal 2017 increased $ 212.1 million from fiscal 2016 primarily due to a $ 111.6 million net increase in cash flow from working capital changes plus higher after-tax cash proceeds from our land and development segment fffds accelerated monetization .
"""


def extract_operating_cash_values(text: str):
    """Parse the table row for operating cash flows for 2018, 2017 and 2016.

    Returns
    -------
    tuple
        (value_2018, value_2017, value_2016) as floats
    """
    pattern = re.compile(r"\|net cash provided by operating activities\|\$\s*([\d\.-]+)\|\$\s*([\d\.-]+)\|\$\s*([\d\.-]+)")
    m = pattern.search(text)
    if not m:
        raise ValueError("Could not locate operating cash flow values in the scenario text.")

    def _to_float(val: str) -> float:
        # remove potential commas and parentheses indicating negatives
        val = val.replace(',', '').strip()
        # if the number is wrapped in parentheses, it is negative (e.g., ( 1298.9 ))
        if val.startswith('(') and val.endswith(')'):
            val = '-' + val[1:-1]
        return float(val)

    op_2018, op_2017, op_2016 = map(_to_float, m.groups())
    return op_2018, op_2017, op_2016


def extract_working_capital_contribution(text: str) -> float:
    """Extract the contribution from working-capital changes (111.6) from narrative."""
    pattern = re.compile(r"\$\s*([\d\.]+)\s+million\s+net increase in cash flow from working capital changes", re.IGNORECASE)
    m = pattern.search(text)
    if not m:
        raise ValueError("Could not locate working capital contribution figure in the scenario text.")
    return float(m.group(1))


def compute_percentage(increase: float, working_capital: float) -> float:
    """Return percentage of increase attributable to working capital."""
    if increase == 0:
        raise ZeroDivisionError("Increase cannot be zero when computing percentage.")
    return (working_capital / increase) * 100.0


def main():
    # ------------------------------------------------------------------
    # 1. Parse data from scenario text.
    # ------------------------------------------------------------------
    op_2018, op_2017, op_2016 = extract_operating_cash_values(SCENARIO_TEXT)
    increase_2017_vs_2016 = op_2017 - op_2016

    working_capital_contribution = extract_working_capital_contribution(SCENARIO_TEXT)

    # ------------------------------------------------------------------
    # 2. Compute the desired percentage.
    # ------------------------------------------------------------------
    percent = compute_percentage(increase_2017_vs_2016, working_capital_contribution)

    # Round to 2 decimal places as appears in the expected answer.
    answer_str = f"{round(percent, 2):.2f}%"
    return answer_str


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial solution for computing the required percentage.")
    parser.add_argument("--output", required=True, help="Path to output answer file.")
    args = parser.parse_args()

    result = main()

    # Write the answer to the specified output file.
    output_path = Path(args.output)
    output_path.write_text(result)
