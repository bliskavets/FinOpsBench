import argparse


def main():
    parser = argparse.ArgumentParser(description="Compute average passenger capacity for Airbus planes in American's fleet (2016).")
    parser.add_argument("--output", required=True, help="Output file path to write the answer.")
    args = parser.parse_args()

    # Re-create the relevant portion of the table contained in the scenario description.
    # Each tuple contains (aircraft_type, average_seating_capacity)
    fleet_table = [
        ("airbus a319", 128),
        ("airbus a320", 150),
        ("airbus a321", 178),
        ("airbusa330-200", 258),
        ("airbusa330-300", 291),
        ("boeing737-800", 160),
        ("boeing757-200", 179),
        ("boeing767-300er", 211),
        ("boeing777-200er", 263),
        ("boeing777-300er", 310),
        ("boeing787-8", 226),
        ("boeing787-9", 285),
        ("embraer 190", 99),
        ("mcdonnell douglasmd-80", 140),
    ]

    # Filter for Airbus planes (all rows whose aircraft_type starts with "airbus")
    airbus_capacities = [cap for aircraft, cap in fleet_table if aircraft.startswith("airbus")]

    # Compute the average passenger capacity
    if not airbus_capacities:
        raise ValueError("No Airbus aircraft found in the table.")

    average_capacity = sum(airbus_capacities) / len(airbus_capacities)

    # The question expects the average as an integer (201)
    answer = str(int(round(average_capacity)))

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
