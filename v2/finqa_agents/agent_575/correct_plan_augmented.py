import argparse
from pathlib import Path

# Import the *augmented* toolset available to the future agent
from tools_augmented import (
    list_available_years,
    describe_metric,
    sum_yearly_premiums,
)


# -----------------------------------------------------------------------------
# Internal helper – mirrors what a good reasoning agent should do
# -----------------------------------------------------------------------------

def difference_ceded_vs_assumed(year: int) -> int:
    """Return (ceded − assumed) premiums for the requested fiscal year.

    The function purposefully touches multiple tools so that the execution path
    resembles the multi-hop reasoning an autonomous agent will have to follow.
    """
    # 1. Verify the year exists – prevents silent failures or incorrect default
    #    assumptions.
    available_years = list_available_years()
    if year not in available_years:
        raise ValueError(f"Year {year} is not present in the database.")

    # 2. (Optional) Retrieve human-readable descriptions to demonstrate another
    #    tool call.  The string results are ignored for the final arithmetic but
    #    highlight how an agent may pick up contextual knowledge.
    _ = describe_metric("ceded")
    _ = describe_metric("assumed")

    # 3. Fetch the *aggregated* ceded and assumed amounts via dedicated helper
    #    tool.  An alternative would be to iterate through individual lines of
    #    business, but that would add boilerplate without changing the logic.
    ceded_total = sum_yearly_premiums(year, premium_type="ceded")
    assumed_total = sum_yearly_premiums(year, premium_type="assumed")

    # 4. Compute the requested difference (ceded minus assumed) and return.
    return ceded_total - assumed_total


# -----------------------------------------------------------------------------
# CLI entry-point – mirrors structure of earlier non-augmented environment
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented DB & tools) for the re-insurance question."
    )
    parser.add_argument("--output", required=True, help="Where to save the plain-text answer.")
    args = parser.parse_args()

    TARGET_YEAR = 2010
    answer = difference_ceded_vs_assumed(TARGET_YEAR)

    Path(args.output).write_text(str(answer), encoding="utf-8")


if __name__ == "__main__":
    main()