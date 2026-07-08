import argparse

from tools_augmented import (
    list_runs_for_year,
    get_run_details,
    get_diversification_benefit_for_run,
    compute_difference,
    round_to_int,
)


###############################################################################
# Helper logic (kept in this file to force the agent to use tools in real run)
###############################################################################

def _select_final_completed_run_id(year: int) -> int:
    """Return the *run_id* for the authoritative (final + completed) run.

    There can be multiple calculation runs for a given year (preliminary,
    archived, failed, etc.).  According to internal policy, only the run whose
    meta-data has *version == 'final'* **and** *status == 'completed'* should
    be used for reporting purposes.
    """
    candidate_runs = list_runs_for_year(year)
    for run_id in candidate_runs:
        details = get_run_details(run_id)
        if details["version"].lower() == "final" and details["status"].lower() == "completed":
            return run_id
    raise ValueError(f"No authoritative run found for year {year}.")


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the change in average IB & Other VaR diversification "
            "benefit between 2010 and 2009 using the *augmented* toolset."
        )
    )
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    # -----------------------------------------------------------------------
    # 1) Identify the authoritative run for each year.
    # -----------------------------------------------------------------------
    run_2010 = _select_final_completed_run_id(2010)
    run_2009 = _select_final_completed_run_id(2009)

    # -----------------------------------------------------------------------
    # 2) Fetch the diversification benefit values (in millions).
    # -----------------------------------------------------------------------
    benefit_2010 = get_diversification_benefit_for_run(run_2010)
    benefit_2009 = get_diversification_benefit_for_run(run_2009)

    # -----------------------------------------------------------------------
    # 3) Compute the change (2010 – 2009) and round to an integer.
    # -----------------------------------------------------------------------
    change_raw = compute_difference(benefit_2010, benefit_2009)
    change_int = round_to_int(change_raw)

    # -----------------------------------------------------------------------
    # 4) Persist the answer for the evaluation harness.
    # -----------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change_int))


if __name__ == "__main__":
    main()
