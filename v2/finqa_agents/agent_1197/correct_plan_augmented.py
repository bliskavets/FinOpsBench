import argparse
from tools_augmented import (
    list_available_states,
    get_all_state_tax_windows,
    filter_current_windows,
    calculate_year_span,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    target_state = "mississippi"

    # ------------------------------------------------------------------
    # Step 1 – verify that the target state exists in the available list
    # ------------------------------------------------------------------
    states = list_available_states()
    if target_state.lower() not in (s.lower() for s in states):
        raise ValueError(f"State '{target_state}' not present in available states list: {states}")

    # ------------------------------------------------------------------
    # Step 2 – fetch *all* tax windows recorded for the state
    # ------------------------------------------------------------------
    all_windows = get_all_state_tax_windows(target_state)
    # all_windows is a list of (start_year, end_year, is_current)

    # ------------------------------------------------------------------
    # Step 3 – keep only the windows that are currently open
    # ------------------------------------------------------------------
    current_windows = filter_current_windows(all_windows)
    if not current_windows:
        raise ValueError(f"No current tax examination windows found for {target_state}.")

    # There could hypothetically be more than one current window; per the tool
    # docstring the earliest-starting one is the relevant one.
    current_windows.sort(key=lambda t: t[0])  # sort by start_year ascending
    start_year, end_year = current_windows[0]

    # ------------------------------------------------------------------
    # Step 4 – compute the span in years (exclusive difference)
    # ------------------------------------------------------------------
    span_years = calculate_year_span(start_year, end_year)

    # ------------------------------------------------------------------
    # Step 5 – write final answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(span_years))


if __name__ == "__main__":
    main()
