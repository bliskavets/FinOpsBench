import argparse
from tools_augmented import (
    list_legislative_acts,
    list_provisions_for_act,
    list_bonus_depreciation_years_for_provision,
    get_bonus_depreciation_rate,
)


TARGET_YEAR = 2012
ANSWER_SUFFIX = "%"  # we always return a string like "50%"


def _find_act_id_for_keyword(keyword: str) -> int:
    """Locate the *act_id* of a legislative act whose name contains the
    supplied *keyword* (case-insensitive).  Raises ``ValueError`` if the act
    cannot be found.  We do this because the DB may contain several acts and
    the agent (or this deterministic solver) must first narrow down the
    relevant one.
    """
    acts = list_legislative_acts()
    for act in acts:
        if keyword.lower() in act["act_name"].lower():
            return act["act_id"]
    raise ValueError(f"No legislative act contains keyword '{keyword}'.")


def _find_bonus_provision_id(act_id: int) -> int:
    """Within the given *act*, find the provision that references *bonus
    depreciation* in its title and return its *provision_id*."""
    provisions = list_provisions_for_act(act_id)
    for prov in provisions:
        if "bonus" in prov["provision_title"].lower() and "depreciation" in prov[
            "provision_title"
        ].lower():
            return prov["provision_id"]
    raise ValueError(
        f"Act {act_id} does not contain a provision related to bonus depreciation."
    )


def solve_question() -> str:
    """Execute a multi-hop deterministic plan that mirrors what an agent is
    expected to do using the augmented toolset.

    Steps
    -----
    1. Discover all legislative acts in the DB and pick the one that enacted
       the relevant bonus-depreciation change (the 2010 Tax Relief Act).
    2. Within that act, locate the provision that talks about bonus
       depreciation.
    3. Inspect which calendar years have bonus-depreciation entries under that
       provision and ensure *2012* is present.
    4. Fetch the concrete bonus-depreciation percentage for 2012.
    5. Return it formatted with a trailing percent sign.
    """

    # Step 1 – identify the act
    act_keyword = "Tax Relief"  # sufficiently unique but not the full name
    act_id = _find_act_id_for_keyword(act_keyword)

    # Step 2 – identify the specific provision
    provision_id = _find_bonus_provision_id(act_id)

    # Step 3 – verify the year exists under that provision
    available_years = list_bonus_depreciation_years_for_provision(provision_id)
    if TARGET_YEAR not in available_years:
        raise ValueError(
            f"The year {TARGET_YEAR} has no bonus-depreciation entry under provision {provision_id}."
        )

    # Step 4 – get the rate
    rate_percent = get_bonus_depreciation_rate(provision_id, TARGET_YEAR)

    # Step 5 – format & return
    return f"{rate_percent}{ANSWER_SUFFIX}"


def main():
    parser = argparse.ArgumentParser(
        description="Deterministic solver for the bonus-depreciation question using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    answer = solve_question()
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
