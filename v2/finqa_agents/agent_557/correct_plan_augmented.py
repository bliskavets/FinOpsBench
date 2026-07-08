import argparse

from tools_augmented import (
    list_obligation_categories,
    list_period_labels,
    get_amount_for_period,
    get_total_contractual_obligations,
    calculate_percentage,
)


def main(output_path: str):
    """Derive the answer (percentage of operating-lease obligations over the
    grand total) by exercising the *augmented* tool set.  The computation is
    deliberately performed through multiple, explicit tool calls so that an
    LLM agent can replicate the exact same reasoning chain.
    """

    # ------------------------------------------------------------------
    # 1) Inspect available metadata so that we adhere to a fully tool-driven
    #    workflow (this mimics discovery behaviour an agent would perform).
    # ------------------------------------------------------------------
    categories = [c.lower() for c in list_obligation_categories()]
    periods = [p.lower() for p in list_period_labels()]

    # Ensure the key entities exist — fail fast if they don’t so that the test
    # harness surfaces a clear error instead of propagating nonsense values.
    if "operating leases" not in categories:
        raise RuntimeError("Category 'operating leases' missing from augmented DB.")
    if "total" not in periods:
        raise RuntimeError("Required period label 'total' not present in DB.")

    # ------------------------------------------------------------------
    # 2) Retrieve the *amount* for the operating-lease category under the
    #    aggregate period label "total" (first hop).
    # ------------------------------------------------------------------
    operating_total = get_amount_for_period("operating leases", "total")
    if operating_total is None:
        raise RuntimeError("Operating-lease total amount is NULL in the DB.")

    # ------------------------------------------------------------------
    # 3) Retrieve the grand total contractual obligations number (second hop).
    # ------------------------------------------------------------------
    grand_total = get_total_contractual_obligations("total")

    # ------------------------------------------------------------------
    # 4) Convert the two raw numbers into a percentage using the dedicated
    #    arithmetic helper (third hop).
    # ------------------------------------------------------------------
    answer = calculate_percentage(operating_total, grand_total, round_to_int=True)

    # ------------------------------------------------------------------
    # 5) Persist the answer so that the evaluation harness can pick it up.
    # ------------------------------------------------------------------
    with open(output_path, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute correct answer for augmented env.")
    parser.add_argument("--output", required=True, help="File to write the final answer string")
    args = parser.parse_args()
    main(args.output)
