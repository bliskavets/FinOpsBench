import argparse
import re

from tools_augmented import (
    list_available_regions,
    fetch_region_metadata,
    fetch_period_info,
    fetch_total_benefit,
)


###########################################################################
# Helper utilities (kept *inside* this module – no direct DB access)      #
###########################################################################

def _pick_us_region_name() -> str:
    """Return the region *name* that corresponds to the U.S. in the database.

    We do *not* hard-code the exact string ("u.s.") because the synthetic
    DB might store the value in a slightly different spelling (e.g. "US",
    "U.S", "united states").  Instead we inspect the list returned by the
    public tool ``list_available_regions`` and pick the entry that *looks*
    like the U.S. using a handful of regex heuristics.
    """

    candidates = list_available_regions()
    pattern = re.compile(r"^(u\.?s\.?|united\s*states)$", re.IGNORECASE)

    for name in candidates:
        if pattern.match(name.strip()):
            return name

    # If heuristics failed, fall back to the original expectation so that we
    # at least *attempt* to proceed instead of crashing immediately.
    return "u.s."


def main():
    """Compute the average annual U.S. benefit payments for 2024–2028.

    The solution relies solely on the *public* tools exposed in
    ``tools_augmented.py`` and purposefully follows a multi-hop reasoning
    chain (region lookup ➜ metadata ➜ period info ➜ total ➜ average).
    """

    parser = argparse.ArgumentParser(description="Solve the pension-benefit question via augmented tools.")
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Determine the *canonical* region name for the United States.
    # ------------------------------------------------------------------
    region_name = _pick_us_region_name()

    # Fetch its metadata (primarily to obtain the numeric surrogate key).
    region_meta = fetch_region_metadata(region_name)
    region_id = int(region_meta["id"])  # convert from str → int

    # ------------------------------------------------------------------
    # 2️⃣  Translate the human period label to (id, start_year, end_year).
    # ------------------------------------------------------------------
    period_label = "2024-2028"
    period_info = fetch_period_info(period_label)
    period_id = int(period_info["id"])
    start_year = int(period_info["start_year"])
    end_year = int(period_info["end_year"])

    # ------------------------------------------------------------------
    # 3️⃣  Retrieve the *total* benefit amount for that region/period pair.
    # ------------------------------------------------------------------
    total_amount = fetch_total_benefit(region_id, period_id)

    # ------------------------------------------------------------------
    # 4️⃣  Compute the average per year over the inclusive span 2024-2028.
    # ------------------------------------------------------------------
    num_years = end_year - start_year + 1
    average_per_year = total_amount / num_years

    answer = f"{average_per_year:.2f}"

    # Persist the result so that the evaluation harness can verify it.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
