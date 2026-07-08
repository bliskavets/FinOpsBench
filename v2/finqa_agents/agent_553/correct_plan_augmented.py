import argparse

from tools_augmented import (
    get_event_losses,
    sum_values,
    compute_ratio,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # --- Step-1: fetch granular event-level losses for each target year --- #
    losses_2014 = get_event_losses(2014)
    losses_2013 = get_event_losses(2013)

    # --- Step-2: aggregate those event losses into yearly totals --- #
    total_2014 = sum_values(losses_2014, precision=2)
    total_2013 = sum_values(losses_2013, precision=2)

    # --- Step-3: derive the requested ratio (2014 ÷ 2013) --- #
    ratio = compute_ratio(total_2014, total_2013, precision=2)

    # Persist the final answer so the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
