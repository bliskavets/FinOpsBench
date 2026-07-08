import sys
from typing import List

# Import the high-level abstractions ("tools") that the agent will later use.
from tools import (
    list_available_property_types,
    get_property_details,
    calculate_sum,
)


TARGET_TYPES = {"triple-net", "seniors housing operating"}


def _select_relevant_types() -> List[str]:
    """Return the subset of property types that are relevant to the question."""
    available = set(list_available_property_types())
    return [ptype for ptype in TARGET_TYPES if ptype in available]


def _fetch_property_counts(property_types: List[str]) -> List[int]:
    """For each *property_type* obtain its `number_of_properties`."""
    counts: List[int] = []
    for ptype in property_types:
        details = get_property_details(ptype)
        if not details:
            raise ValueError(f"Missing details for property type: {ptype}")
        counts.append(details["number_of_properties"])
    return counts


def main():
    # Parse --output <file> argument
    output_path = None
    for i, arg in enumerate(sys.argv):
        if arg == "--output" and i + 1 < len(sys.argv):
            output_path = sys.argv[i + 1]
            break
    if output_path is None:
        print("Usage: python correct_plan.py --output <file>")
        sys.exit(1)

    relevant_types = _select_relevant_types()
    counts = _fetch_property_counts(relevant_types)
    answer = calculate_sum(counts)

    # Persist the answer
    with open(output_path, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
