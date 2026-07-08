import argparse
from tools import list_reorg_item_names, get_item_amount, get_total_reorg_amount, compute_percentage


def main(output_path: str):
    # Step 1 – choose the relevant year from the question
    year = 2013

    # Step 2 – find the exact item name that corresponds to the labour-related deemed claim.
    #          We do not hard-code the literal string. Instead, we look it up among the
    #          available reorganisation-item names for the year and pick the one that
    #          contains the keywords "labor" and "deemed" (case-insensitive).
    labour_item_name = None
    for name in list_reorg_item_names(year):
        lowered = name.lower()
        if "labor" in lowered and "deemed" in lowered:
            labour_item_name = name
            break

    if labour_item_name is None:
        raise RuntimeError("Could not locate the labour-related deemed claim row in the DB")

    # Step 3 – fetch the component amount and the total amount for the year
    labour_amount = get_item_amount(labour_item_name, year)
    total_amount = get_total_reorg_amount(year)

    if labour_amount is None or total_amount is None:
        raise RuntimeError("Amounts missing from database – cannot compute answer")

    # Step 4 – compute the percentage with one decimal place, as required by the expected answer
    answer_str = compute_percentage(labour_amount, total_amount, digits=1)

    # Step 5 – write the result to the designated output file
    with open(output_path, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer should be stored")
    args = parser.parse_args()
    main(args.output)
