import argparse

# Import augmented tools
from tools_augmented import (
    find_modification_ids_by_phrase,
    get_modification_charge,
    compute_ratio,
)


###############################################################################
# Correct plan for AUGMENTED environment
# ---------------------------------------------------------------------------
# Steps the script follows (mirrors what a competent agent should do):
# 1. Locate the modification category describing the scenario – we search for
#    a distinctive phrase that appears in the narrative ("vesting and exercise
#    terms for terminated"). The helper tool returns *mod_id*(s).
# 2. Retrieve the recognised charge for that specific modification in 2005.
# 3. Retrieve the recognised charge for the same modification in 2004.
# 4. Compute the ratio 2005 / 2004 using the provided compute_ratio tool
#    (rounded to two decimals).
# 5. Persist the answer to the designated output file.
###############################################################################

SEARCH_PHRASE = "vesting and exercise terms for terminated"  # key phrase from scenario

def main(output_path: str):
    # --- 1. Identify correct mod_id(s) ---
    candidate_ids = find_modification_ids_by_phrase(SEARCH_PHRASE)
    if not candidate_ids:
        raise RuntimeError("No modification category found that matches the search phrase.")

    # The scenario states only one relevant category, so take the first match.
    mod_id = candidate_ids[0]

    # --- 2 & 3. Pull recognised charges for 2005 and 2004 ---
    charge_2005 = get_modification_charge(mod_id, 2005)
    charge_2004 = get_modification_charge(mod_id, 2004)

    # --- 4. Compute ratio rounded to 2 decimals ---
    ratio = compute_ratio(charge_2005, charge_2004)

    # --- 5. Write result ---
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"{ratio:.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute ratio of recognised charges (2005 / 2004) in augmented env.")
    parser.add_argument("--output", required=True, help="File path to write the computed answer.")
    args = parser.parse_args()

    main(args.output)
