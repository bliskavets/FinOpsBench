import argparse

# Import the augmented tool set (agent-facing helpers)
from tools_augmented import (
    list_all_pool_names,
    find_pools_by_keyword,
    get_allowance_billion_for_pool,
    get_carrying_amount_billion_for_pool,
)


###############################################################################
# Correct Plan (augmented environment)
# -----------------------------------
# 1. Identify the exact pool name that refers to the prime mortgage & option
#    ARM pools.  We purposely avoid hard-coding the name.  Instead, we first
#    obtain *all* pool names and then narrow them down via a keyword search
#    tool to simulate a multi-hop reasoning path.
# 2. With the resolved pool name, fetch the two separate numeric facts that are
#    needed (allowance and carrying amount) through their dedicated tools.
# 3. Compute the desired ratio and round it to three decimal places as in the
#    reference answer.
###############################################################################

def resolve_relevant_pool_name() -> str:
    """Return the canonical pool name that contains the word 'prime'."""
    all_pools = list_all_pool_names()

    # Use the keyword helper to filter candidates containing "prime"
    prime_candidates = find_pools_by_keyword("prime")

    # Cross-check that the candidate we expect is indeed in the DB
    for pool in prime_candidates:
        if "option" in pool.lower() and "arm" in pool.lower():
            return pool

    raise RuntimeError("Could not resolve the Prime Mortgage and Option ARM pool name.")


def compute_ratio_for_pool(pool_name: str) -> float:
    allowance = get_allowance_billion_for_pool(pool_name)  # in billions
    carrying = get_carrying_amount_billion_for_pool(pool_name)  # in billions
    return allowance / carrying


def main():
    parser = argparse.ArgumentParser(description="Compute the requested ratio in the augmented environment.")
    parser.add_argument("--output", required=True, help="Path where the answer should be written.")
    args = parser.parse_args()

    pool_name = resolve_relevant_pool_name()
    ratio = compute_ratio_for_pool(pool_name)

    answer_str = f"{ratio:.3f}"
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()
