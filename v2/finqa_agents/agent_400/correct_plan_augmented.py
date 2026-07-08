import argparse
from typing import List

from tools_augmented import (
    list_models_in_airline,
    get_manufacturer_for_model,
    compute_average_capacity_for_models,
)


def average_airbus_capacity_for_airline(airline_name: str) -> int:
    """Compute the rounded average passenger capacity of all Airbus aircraft
    in *airline_name*'s fleet using the augmented tool set.
    """
    # 1. Enumerate every aircraft model that belongs to the airline.
    models_in_fleet: List[str] = list_models_in_airline(airline_name)
    if not models_in_fleet:
        raise RuntimeError(f"No fleet information found for airline: {airline_name}")

    # 2. Keep only those whose manufacturer is Airbus.
    airbus_models: List[str] = []
    for model in models_in_fleet:
        manufacturer = get_manufacturer_for_model(model)
        if manufacturer is None:
            # If manufacturer information is missing we ignore the model (robustness).
            continue
        if manufacturer.lower() == "airbus":
            airbus_models.append(model)

    if not airbus_models:
        raise RuntimeError(f"No Airbus aircraft found for airline: {airline_name}")

    # 3. Compute average capacity using a dedicated helper.
    avg_capacity: int | None = compute_average_capacity_for_models(airbus_models)
    if avg_capacity is None:
        raise RuntimeError("Could not compute average seating capacity – missing specs.")

    return avg_capacity


def main():
    parser = argparse.ArgumentParser(description="Solve: average passenger capacity for Airbus planes in American's fleet.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    answer_int = average_airbus_capacity_for_airline("American Airlines")

    # Persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()
