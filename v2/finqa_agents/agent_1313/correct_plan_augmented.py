import argparse
from tools_augmented import (
    list_all_entities,
    find_company_ids_by_keyword,
    get_company_name,
    get_date_id,
    get_cumulative_return,
    compute_absolute_difference,
)


def _resolve_unique_company(desired_substring: str) -> int:
    """Return the unique company_id whose *name* contains `desired_substring`.

    The augmented DB intentionally contains name collisions such as
    "e*trade group" vs. "e*trade financial corporation".  We therefore:

    1. Search for every id whose *name* includes the substring.
    2. If multiple matches exist, pick the one whose name *most closely* matches –
       here defined as the longest common substring match (i.e., the most
       characters in common).  For our tiny dataset this heuristic is trivial
       yet demonstrates an extra reasoning hop that an agent would need to
       replicate.
    """
    desired_substring_lc = desired_substring.lower()
    candidate_ids = find_company_ids_by_keyword(desired_substring_lc)
    if not candidate_ids:
        raise ValueError(f"No company name contains '{desired_substring}'.")

    if len(candidate_ids) == 1:
        return candidate_ids[0]

    # Disambiguate
    best_id = None
    best_score = -1
    for cid in candidate_ids:
        name = get_company_name(cid)
        # simple similarity: number of overlapping characters
        overlap = len(set(name) & set(desired_substring_lc))
        if overlap > best_score:
            best_score = overlap
            best_id = cid
    return best_id


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer must be written")
    args = parser.parse_args()

    # 1. Resolve company IDs for the two entities of interest ----------------
    e_trade_id = _resolve_unique_company("e*trade financial corporation")
    sp_super_id = _resolve_unique_company("s&p super cap diversified financials")

    # 2. Obtain the date_id for the required period (12/07) ------------------
    date_code = "12/07"
    date_id = get_date_id(date_code)

    # 3. Fetch cumulative total returns for each entity ----------------------
    e_trade_return = get_cumulative_return(e_trade_id, date_id)
    sp_super_return = get_cumulative_return(sp_super_id, date_id)

    # 4. Compute absolute difference ----------------------------------------
    diff = compute_absolute_difference(e_trade_return, sp_super_return, decimals=2)

    answer = f"{diff}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
