import argparse
from typing import List

from tools_augmented import (
    find_metric_ids_by_keyword,
    get_metric_name,
    get_year_id,
    get_rate_for_metric_year,
    compute_percentage_point_difference,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
TARGET_YEAR = 2017

# Canonical (human-readable) metric names we ultimately want.  We will use them
# as *filters* after an initial fuzzy search so that the reasoning path spans
# several tool invocations.
GAAP_METRIC_CANONICAL = "u.s. gaap effective tax rate from continuing operations"
NON_GAAP_METRIC_CANONICAL = "adjusted effective income tax rate 2014 non-gaap"


# ---------------------------------------------------------------------------
# Helper Functions (deterministic, pure Python)
# ---------------------------------------------------------------------------

def _select_metric_id(keyword: str, must_contain: str) -> int:
    """Return **one** metric_id that both matches the *keyword* search and whose
    metric_name contains the *must_contain* phrase (case-insensitive).

    This helper forces a two-step procedure – first a *broad* lookup via
    `find_metric_ids_by_keyword`, followed by a *narrow* client-side filter –
    mirroring the type of reasoning an agent is expected to perform.
    """
    candidate_ids: List[int] = find_metric_ids_by_keyword(keyword)
    if not candidate_ids:
        raise ValueError(f"No metrics found that contain keyword '{keyword}'.")

    # Filter candidates based on the more specific string requirement.
    matching: List[int] = []
    for m_id in candidate_ids:
        name = get_metric_name(m_id).lower()
        if must_contain.lower() in name:
            matching.append(m_id)

    if len(matching) == 0:
        raise ValueError(
            f"No metric among {candidate_ids} contains the phrase '{must_contain}'."
        )
    if len(matching) > 1:
        raise ValueError(
            f"Ambiguous: multiple metrics match the requirement -> ids={matching}."
        )
    return matching[0]


# ---------------------------------------------------------------------------
# Core computation – mirrors the *optimal* multi-hop plan
# ---------------------------------------------------------------------------

def compute_answer() -> str:
    """Derive the requested percentage-point difference using only public tools.
    """
    # 1️⃣ Identify the metric IDs through an exploratory + refinement process
    gaap_metric_id = _select_metric_id("gaap", GAAP_METRIC_CANONICAL)
    non_gaap_metric_id = _select_metric_id("non-gaap", NON_GAAP_METRIC_CANONICAL)

    # 2️⃣ Translate the calendar year into the surrogate key used in the DB
    year_id = get_year_id(TARGET_YEAR)

    # 3️⃣ Pull the *numeric* rates for each metric / year combination
    gaap_rate = get_rate_for_metric_year(gaap_metric_id, year_id)
    non_gaap_rate = get_rate_for_metric_year(non_gaap_metric_id, year_id)

    # 4️⃣ Compute the formatted difference (gaap − non_gaap)
    answer = compute_percentage_point_difference(gaap_rate, non_gaap_rate, decimals=1)
    return answer


# ---------------------------------------------------------------------------
# CLI wrapper (writes answer to a file)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the difference between U.S. GAAP and adjusted non-GAAP "
            "effective tax rates for 2017 using the *augmented* toolset & DB."
        )
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the computed answer should be written.",
    )
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
