import argparse

from tools_augmented import (
    get_segment_id_by_name,
    get_segment_earnings_million_usd,
    add_numbers,
)


# ---------------------------------------------------------------------------
# correct_plan_augmented.py – Golden-path solution that **matches** the logic
# an ideal agent should discover when working with the *augmented* toolbox.
# ---------------------------------------------------------------------------
# Steps (explicit reasoning-hops):
#   1.   Translate human segment label → internal surrogate ID.
#   2-3. Retrieve primitive earnings facts (two separate queries).
#   4.   Compose the two numbers through an addition helper.
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="File where the final answer will be written (plain string)",
    )
    args = parser.parse_args()

    # 1️⃣  Name → id ---------------------------------------------------------
    blackrock_id = get_segment_id_by_name("BlackRock")

    # 2️⃣  & 3️⃣  Fetch earnings for the two fiscal years -------------------
    earnings_2011 = get_segment_earnings_million_usd(blackrock_id, 2011)
    earnings_2010 = get_segment_earnings_million_usd(blackrock_id, 2010)

    # 4️⃣  Combine -----------------------------------------------------------
    total = add_numbers([earnings_2011, earnings_2010])  # should be 361 + 351 = 712

    # Persist answer --------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(total))


if __name__ == "__main__":
    main()