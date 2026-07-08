import argparse

from tools_augmented import (
    resolve_entity_id,
    resolve_date_id,
    fetch_cumulative_return_by_ids,
    is_first_value_greater,
)


def solve_question():
    """Determine whether Apple outperformed the S&P Information Technology
    Index in September 2018 using the layered augmented-environment tools.

    Multi-hop chain:
      1. Resolve the human-readable entities to their internal primary keys.
      2. Resolve the date label to its internal primary key.
      3. Fetch the cumulative total return for each (entity_id, date_id).
      4. Compare the two numeric values.
    """

    # Step 1: resolve entity names to internal IDs
    apple_id = resolve_entity_id("apple inc .")
    it_index_id = resolve_entity_id("s&p information technology index")

    # Step 2: resolve the required date label
    september_2018_id = resolve_date_id("september2018")

    # Step 3: fetch the cumulative returns
    apple_return = fetch_cumulative_return_by_ids(apple_id, september_2018_id)
    it_return = fetch_cumulative_return_by_ids(it_index_id, september_2018_id)

    # Step 4: compare the two returns
    apple_outperformed = is_first_value_greater(apple_return, it_return)

    return "yes" if apple_outperformed else "no"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the correct answer inside the augmented environment."
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = solve_question()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":  # pragma: no cover
    main()