import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent tooling. Install with `pip install smolagents`."
    )

# ---------------------------------------------------------------------------
# Domain-specific back-end functions
# ---------------------------------------------------------------------------
import tools_augmented as _t

# NOTE:  smolagents automatically builds a JSON-schema for each tool from the
# docstring.  Therefore **every** parameter appearing in the function
# signature *must* be documented in the docstring under an "Args:" section.
# Omitting a parameter description will raise the DocstringParsingException we
# hit earlier.  We fix that by providing explicit, PEP-style docstrings for
# every wrapper below.


@make_tool
def find_property_ids_by_name(name_substring: str) -> List[int]:
    """Return database id(s) for properties whose *name* contains the given substring.

    Args:
        name_substring: Case-insensitive text fragment to search for inside the
            property name (e.g. "fifth avenue").

    Returns:
        A list of integer *property_id* values that match the search term.  The
        list is empty if no property is found.
    """
    return _t.find_property_ids_by_name(name_substring)


@make_tool
def get_latest_interest_percent(property_id: int) -> float:
    """Return the most recent *interest_percent* acquired for a property.

    Args:
        property_id: Primary-key identifier of the property as obtained from
            ``find_property_ids_by_name``.

    Returns:
        Percentage of economic interest (e.g. 49.9) most recently acquired by
        the company.
    """
    return _t.get_latest_interest_percent(property_id)


@make_tool
def get_valuation_by_type(property_id: int, valuation_type: str) -> float:
    """Fetch a valuation amount (in millions USD) for a given property & type.

    Args:
        property_id: Primary-key identifier of the property.
        valuation_type: Valuation category (e.g. "consolidated_interest").

    Returns:
        Valuation expressed in **millions** of USD.
    """
    return _t.get_valuation_by_type(property_id, valuation_type)


@make_tool
def convert_percent_to_fraction(percent: float) -> float:
    """Convert a numeric percentage into its decimal fraction.

    Args:
        percent: Percentage value such as 49.9.

    Returns:
        Decimal fraction representation, e.g. 0.499.
    """
    return _t.convert_percent_to_fraction(percent)


@make_tool
def convert_millions_to_dollars(millions: float) -> float:
    """Convert millions of dollars into plain dollars.

    Args:
        millions: Amount expressed in millions (e.g. 245.7).

    Returns:
        Same amount in *dollars* (e.g. 245700000.0).
    """
    return _t.convert_millions_to_dollars(millions)


@make_tool
def multiply_values(a: float, b: float) -> float:
    """Multiply two numeric values.

    Args:
        a: First operand.
        b: Second operand.

    Returns:
        The product ``a * b``.
    """
    return _t.multiply_values(a, b)

# ---------------------------------------------------------------------------
# Optional distraction tools – still need proper docstrings to satisfy the
# schema generator, even if they are irrelevant for the target task.
# ---------------------------------------------------------------------------

@make_tool
def list_properties_in_city(city: str) -> List[str]:
    """List property names located in a given city (distractor tool).

    Args:
        city: City name to search, case-insensitive (e.g. "New York").

    Returns:
        Alphabetically-sorted list of property names in *city*.
    """
    return _t.list_properties_in_city(city)


@make_tool
def get_tax_assessed_value(property_id: int) -> float:
    """Return the latest *tax_assessed* valuation (distractor tool).

    Args:
        property_id: Primary-key identifier of the property.

    Returns:
        Tax assessed valuation in millions of USD.
    """
    return _t.get_tax_assessed_value(property_id)


@make_tool
def get_outstanding_mortgage_balance(property_id: int) -> float:
    """Return the current outstanding mortgage balance (in millions, distraction).

    Args:
        property_id: Primary-key identifier of the property.

    Returns:
        Outstanding mortgage balance expressed in millions of USD.
    """
    return _t.get_outstanding_mortgage_balance(property_id)


# The full list of Tool objects to expose to the LLM.
_TOOL_OBJECTS = [
    find_property_ids_by_name,
    get_latest_interest_percent,
    get_valuation_by_type,
    convert_percent_to_fraction,
    convert_millions_to_dollars,
    multiply_values,
    # Distractors
    list_properties_in_city,
    get_tax_assessed_value,
    get_outstanding_mortgage_balance,
]

# ---------------------------------------------------------------------------
# Helper – build the agent instance
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a ``ToolCallingAgent`` wired to our tools.

    Args:
        model_name: OpenAI chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key: OpenAI API key (can be ``None`` if env var OPENAI_API_KEY set).
        api_base: Optional override for the OpenAI base URL.

    Returns:
        An initialised ``ToolCallingAgent`` ready for ``run(system_prompt)``.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=15,          # generous allowance
        verbosity_level=0,     # suppress stdout; full trace saved separately
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point – required by evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent on the given system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial QA LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File that will contain the agent’s final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the detailed reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Instantiate & run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(str(result.output).strip(), encoding="utf-8")

    verbose_payload = {
        "final_answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
