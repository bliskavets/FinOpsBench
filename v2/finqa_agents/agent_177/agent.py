import argparse
import json
from pathlib import Path
from typing import Optional, List, Any

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – expected in evaluation env
    raise ImportError(
        "The 'smolagents' package must be installed to run the agent.\n"
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_country_code,
    lookup_rate_type_id,
    fetch_average_rate,
    calculate_rate_difference,
    list_countries,
    list_rate_types,
    fetch_all_rates_for_country_year,
)

###############################################################################
#                            smolagents tool wrappers                         #
###############################################################################
# NOTE:  The @make_tool decorator introspects the docstring to build a JSON   #
# schema for the function.  Therefore *every* argument must be documented.   #
###############################################################################

@make_tool
def lookup_country_code_tool(country_name: str) -> str:
    """Return the ISO-style country code for a given country.

    Args:
        country_name: The full country name, e.g. "United States".

    Returns:
        Two-letter country code, e.g. "US".
    """
    return lookup_country_code(country_name)


@make_tool
def lookup_rate_type_id_tool(rate_type_name: str) -> int:
    """Return the internal identifier for an interest-rate category.

    Args:
        rate_type_name: Human-readable rate type name, e.g. "Federal Funds".

    Returns:
        Numeric primary-key ID corresponding to *rate_type_name*.
    """
    return lookup_rate_type_id(rate_type_name)


@make_tool
def fetch_average_rate_tool(country_code: str, year: int, rate_type_id: int) -> float:
    """Fetch the average interest rate for (country, year, rate type).

    Args:
        country_code: ISO-style code such as "US".
        year: Calendar year (e.g. 2009).
        rate_type_id: Primary-key ID from the *rate_types* table.

    Returns:
        Average rate expressed as a percentage (e.g. 1.94 for 1.94%).
    """
    return fetch_average_rate(country_code, year, rate_type_id)


@make_tool
def calculate_rate_difference_tool(later_year_rate: float, earlier_year_rate: float) -> float:
    """Compute the change between two rates (percentage-points).

    Args:
        later_year_rate: The rate for the later year (e.g. 2009).
        earlier_year_rate: The rate for the earlier year (e.g. 2008).

    Returns:
        *later_year_rate − earlier_year_rate* expressed in percentage-points.
    """
    return calculate_rate_difference(later_year_rate, earlier_year_rate)

# ----------------------------- Distractor tools -----------------------------

@make_tool
def list_countries_tool() -> List[str]:
    """List all country names present in the database.

    Returns:
        A list of country names (strings).
    """
    return list_countries()


@make_tool
def list_rate_types_tool() -> List[str]:
    """List all available interest-rate categories.

    Returns:
        A list of interest-rate type names.
    """
    return list_rate_types()


@make_tool
def fetch_all_rates_for_country_year_tool(country_code: str, year: int) -> List[Any]:
    """Return every (rate_type, value) pair for the given country and year.

    Args:
        country_code: ISO-style country code, e.g. "US".
        year: Calendar year.

    Returns:
        A list of tuples *(rate_type_name, avg_rate_percent)*.
    """
    return fetch_all_rates_for_country_year(country_code, year)

###############################################################################
#                               Agent builder                                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the domain tools.

    Args:
        model_name: OpenAI chat-model name (e.g. "gpt-3.5-turbo-0613").
        api_key: OpenAI API key.
        api_base: Optional non-default OpenAI API base URL.

    Returns:
        A configured *ToolCallingAgent* instance.
    """

    tools = [
        lookup_country_code_tool,
        lookup_rate_type_id_tool,
        fetch_average_rate_tool,
        calculate_rate_difference_tool,
        # Distractors
        list_countries_tool,
        list_rate_types_tool,
        fetch_all_rates_for_country_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        return_full_result=True,
    )
    return agent

###############################################################################
#                                CLI driver                                  #
###############################################################################

def main() -> None:
    """Entry-point for running the LLM agent from the command line."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional non-default OpenAI base URL")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent’s reasoning / tool-call trace will be stored",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip() if isinstance(result.output, str) else str(result.output)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialise verbose trace safely
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.as_dict() if hasattr(m, "as_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
