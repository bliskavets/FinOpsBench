import argparse

"""
correct_plan.py

This script is the *reference implementation* that demonstrates how the
available tools (from tools.py) can be composed – in more than one hop – to
obtain the answer to the question:

    "what is the par value of the redeemed preferred a units , in millions?"

The reasoning chain is:
    1. Ask the database (via the `get_all_unit_types` tool) which unit types
       exist.  Verify that the target type – "preferred a units" – is indeed
       present.
    2. Once confirmed, call `get_par_value_millions` for that specific unit
       type to retrieve the numeric value.

The answer is then written to the path supplied with the --output argument.
"""

from tools import get_all_unit_types, get_par_value_millions

TARGET_UNIT_TYPE = "preferred a units"


def derive_answer() -> str:
    """Derive the answer using the public tools.

    This intentionally performs two tool calls (discovery + retrieval) so that
    it mirrors a realistic multi-step reasoning path that an autonomous agent
    might follow.
    """

    # 1) Discover which unit types are available.
    available_types = get_all_unit_types()

    # Basic sanity-check to make sure the expected row is there.
    if TARGET_UNIT_TYPE not in [t.lower() for t in map(str.lower, available_types)]:
        raise RuntimeError(f"Expected unit type '{TARGET_UNIT_TYPE}' not found in DB")

    # 2) Fetch the required par value (in millions).
    par_value_mn = get_par_value_millions(TARGET_UNIT_TYPE)

    if par_value_mn is None:
        raise RuntimeError("Par value could not be retrieved – inconsistent DB state")

    # Convert to string as the evaluation framework expects a textual answer.
    return str(par_value_mn)


def main():
    parser = argparse.ArgumentParser(description="Compute the correct answer using the reference plan")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    answer = derive_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
