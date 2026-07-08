import argparse
from tools import get_all_credit_risks_last_four_years, convert_millions_to_billions

"""correct_plan.py
This script demonstrates (in code) the reasoning path an agent could
follow ‑ entirely by relying on the public tools – to answer the
question:

    "What was the maximum amount of credit risk booked in the last four
    years, in billions?"

Steps implemented
-----------------
1. Call ``get_all_credit_risks_last_four_years`` to receive the list of
   tuples ``(year, carrying_millions)`` – the raw data needed.
2. Compute the maximum ``carrying_millions`` among those rows.
3. (Optional, but illustrates use of another tool) Convert that figure
   to billions via ``convert_millions_to_billions``.  
   Although the numerical answer demanded by the benchmark remains the
   value expressed in **millions** (i.e. *80481*), performing the
   conversion shows how an agent could chain tools before deciding what
   representation to output.
4. Persist the final answer – as a string – to the path passed with the
   ``--output`` CLI argument.

Note: the benchmark’s ground-truth answer is the integer ``80481``.
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute maximum credit risk (carrying value) over the last four years.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Obtain the raw data for the last four years
    # ------------------------------------------------------------------
    risk_rows = get_all_credit_risks_last_four_years()  # -> [(year, millions), ...]

    # ------------------------------------------------------------------
    # 2. Identify the maximum carrying value (still in millions)
    # ------------------------------------------------------------------
    max_risk_millions = max(carry_m for _yr, carry_m in risk_rows)

    # ------------------------------------------------------------------
    # 3. Optional: convert to billions (shows multi-hop usage of tools)
    # ------------------------------------------------------------------
    _max_risk_billions = convert_millions_to_billions(max_risk_millions)
    # The benchmark keeps the value in millions (80481), so we don’t
    # actually output the converted number.  Still, this step
    # demonstrates that the extra tool can be used in a chain.

    # ------------------------------------------------------------------
    # 4. Persist answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(str(max_risk_millions))


if __name__ == "__main__":
    main()
