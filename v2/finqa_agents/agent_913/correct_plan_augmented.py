import argparse
import tools_augmented as tools

"""correct_plan_augmented.py
================================
Deterministic, non-agentic implementation of the reasoning chain that an
LLM agent is expected to reconstruct when interacting with the *augmented*
synthetic environment.

The goal is to answer the question:
    "What is the dollar amount in millions of letters of credit that can be
     issued under the August 2021 credit facility?"

The computation intentionally *avoids* calling the one-shot helper
`compute_loc_sub_limit_million` so that the logic stays multi-hop and mirrors
what an agent must do with the public toolset.
"""

# ---------------------------------------------------------------------------
# Helper functions implementing the reasoning steps
# ---------------------------------------------------------------------------

def identify_company(target_substring: str) -> str:
    """Return the exact company name that contains the provided substring."""
    for name in tools.list_companies():
        if target_substring.lower() in name.lower():
            return name
    raise RuntimeError(f"Company containing '{target_substring}' not found.")


def locate_august_2021_facility(company_name: str) -> str:
    """Return the *facility code* for the August-2021 credit facility.

    Strategy:
        1. Query facilities maturing in 2021 for the company (reduces space).
        2. For each candidate code, pull its overview and look for the month
           '08' (August) in the maturity date as well as the keyword "August"
           in the description.  The first match is assumed to be the target.
    """
    cand_codes = tools.facilities_maturing_in(company_name, 2021)
    if not cand_codes:
        raise RuntimeError("No facilities maturing in 2021 were found.")

    for code in cand_codes:
        info = tools.get_facility_overview(code)
        if info["maturity_date"].startswith("2021-08") or "august" in info["description"].lower():
            return code

    # Fallback: if unique candidate exists, use it anyway
    if len(cand_codes) == 1:
        return cand_codes[0]

    raise RuntimeError("Unable to uniquely identify the August 2021 facility.")


def compute_loc_sub_limit_million(facility_code: str) -> int:
    """Compute LOC sub-limit = commitment * pct // 100 (in millions)."""
    overview = tools.get_facility_overview(facility_code)
    commitment = overview["commitment_million"]
    pct = tools.get_loc_percentage(facility_code)
    return commitment * pct // 100


# ---------------------------------------------------------------------------
# Main execution flow
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Derive answer using augmented tools.")
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    # 1. Resolve full company name for Entergy Texas.
    company = identify_company("Entergy Texas")

    # 2. Pinpoint the August-2021 credit facility (returns facility *code*).
    facility_code = locate_august_2021_facility(company)

    # 3. Compute the LOC dollar amount (in millions) allowed.
    answer_millions = compute_loc_sub_limit_million(facility_code)

    # 4. Persist result as plain string.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_millions))


if __name__ == "__main__":
    main()
