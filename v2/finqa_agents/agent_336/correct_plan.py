import argparse
from pathlib import Path

from tools import (
    get_revenue,
    get_working_capital,
    average,
    ratio,
    round_to_one_decimal,
)

"""
correct_plan.py
----------------
This script demonstrates – in plain Python without any agentic reasoning – one
concrete chain-of-thought that reaches the final answer to the question:

    "What is the working-capital turnover in 2015?"

The calculation follows standard finance practice:
    Working-capital turnover = Revenue ÷ Average working capital

Average working capital for 2015 is computed as the mean of the 2014 and 2015
closing balances.

The script purposefully uses the higher-level helper functions exported from
`tools.py` so that it mirrors the multi-hop trajectory expected from an LLM
agent later on.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve raw figures via the data-access tools
    # ------------------------------------------------------------------
    revenue_2015 = get_revenue(2015)
    wc_2014 = get_working_capital(2014)
    wc_2015 = get_working_capital(2015)

    # ------------------------------------------------------------------
    # 2. Compute average working capital (one hop of arithmetic)
    # ------------------------------------------------------------------
    avg_working_capital = average([wc_2014, wc_2015])  # millions USD

    # ------------------------------------------------------------------
    # 3. Calculate the turnover ratio (second hop of arithmetic)
    # ------------------------------------------------------------------
    turnover_raw = ratio(revenue_2015, avg_working_capital)

    # ------------------------------------------------------------------
    # 4. Round to one decimal place, as is customary in such disclosures
    # ------------------------------------------------------------------
    turnover_rounded = round_to_one_decimal(turnover_raw)

    # ------------------------------------------------------------------
    # 5. Persist the answer exactly as expected by the evaluation harness
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(turnover_rounded))


if __name__ == "__main__":
    main()
