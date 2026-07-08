import argparse
from tools_augmented import (
    search_company_ids,
    get_company_name,
    get_period_id,
    get_shareholder_index_value,
    compute_percentage_return,
)

# ---------------------------------------------------------------------------
# Constants that encode the query we have to answer.
# ---------------------------------------------------------------------------
COMPANY_SEARCH_TEXT = "fidelity national information services inc ."
TARGET_PERIOD_LABEL = "12/12"
BASE_INDEX_VALUE = 100.0  # the scale is normalised to 100 at start of graph


# ---------------------------------------------------------------------------
# Helper – find *the* company id that matches the textual description in the
# problem statement.  We purposefully try to be robust against the possibility
# of multiple partial matches by subsequently validating the official name.
# ---------------------------------------------------------------------------

def resolve_company_id() -> int:
    candidate_ids = search_company_ids(COMPANY_SEARCH_TEXT)
    if not candidate_ids:
        raise ValueError("No company matches the provided text fragment.")

    # If more than one candidate is returned, keep only those whose official
    # name actually starts with the full search text (case-insensitive).  In
    # the ground-truth dataset there will be exactly one such company.
    for cid in candidate_ids:
        official_name = get_company_name(cid)
        if official_name.lower().startswith(COMPANY_SEARCH_TEXT.lower()):
            return cid

    # If we fall through, the DB contents are inconsistent with expectations.
    raise RuntimeError("Unable to uniquely resolve the company id.")


# ---------------------------------------------------------------------------
# Main execution path – follows a multi-hop tool usage sequence mirroring how
# an LLM-based agent would have to collect the information.
# ---------------------------------------------------------------------------

def main(output_path: str):
    # 1) Resolve the numeric id of Fidelity National Information Services.
    company_id = resolve_company_id()

    # 2) Translate textual period label ('12/12') into its internal id.
    period_id = get_period_id(TARGET_PERIOD_LABEL)

    # 3) Retrieve the cumulative index value for the identified company/period.
    final_index_value = get_shareholder_index_value(company_id, period_id)

    # 4) Convert index value to percentage cumulative return over base year.
    cumulative_return = compute_percentage_return(final_index_value, BASE_INDEX_VALUE)

    # 5) Format the answer as required and persist.
    answer = f"{cumulative_return:.2f}%"
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()
    main(args.output)