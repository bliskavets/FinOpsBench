import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency -------------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _tool  # decorator that registers a function as a tool
    from smolagents.models import OpenAIModel  # chat-model wrapper used by smolagents
except ImportError as exc:  # pragma: no cover – the evaluation runtime is expected to have it
    raise ImportError(
        "The 'smolagents' package is required but was not found. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset ----------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    list_all_assumption_names,
    get_option_assumption_value,
    average_numbers,
    list_peer_company_volatilities,
    get_macro_indicator_value,
)

###############################################################################
#                              Tool wrappers                                 #
###############################################################################
# NOTE:  The smolagents library auto-generates a JSON schema for each tool   #
#        based on its *type hints* **and** the docstring.  Every parameter    #
#        must therefore be documented under an "Args:" section, otherwise    #
#        schema generation raises an exception (which is what happened in    #
#        the previous step).  All docstrings below follow the Google style   #
#        convention expected by smolagents.                                  #
###############################################################################


@_tool
def list_available_fiscal_years_tool(start_year: Optional[int] = None, end_year: Optional[int] = None) -> List[int]:
    """Return an ascending list of fiscal years that contain option-pricing data.

    Args:
        start_year: If provided, only years **greater than or equal to** this value are
            returned.
        end_year: If provided, only years **less than or equal to** this value are
            returned.

    Returns:
        A list of fiscal years sorted in ascending order.
    """
    return list_available_fiscal_years(start_year, end_year)


@_tool
def list_all_assumption_names_tool() -> List[str]:
    """Return every assumption name stored for option-pricing (e.g. ``expected_volatility``).

    Returns:
        A list of assumption names sorted alphabetically.
    """
    return list_all_assumption_names()


@_tool
def get_option_assumption_value_tool(fiscal_year: int, assumption_name: str) -> float:
    """Fetch a specific option-pricing assumption for a given fiscal year.

    Args:
        fiscal_year: The year for which the assumption value should be retrieved
            (e.g. ``2009``).
        assumption_name: The column / metric to retrieve (e.g. ``"expected_volatility"``).

    Returns:
        The numeric value of the requested assumption.
    """
    return get_option_assumption_value(fiscal_year, assumption_name)


@_tool
def average_numbers_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of a list of numbers.

    Args:
        numbers: A **non-empty** list of floating-point values.

    Returns:
        The arithmetic mean of ``numbers``.
    """
    return average_numbers(numbers)


# -------------------------- Supplementary / noise ---------------------------

@_tool
def list_peer_company_volatilities_tool(fiscal_year: int) -> List[Dict[str, float]]:
    """Return peer-company volatility data (distractor tool – not needed here).

    Args:
        fiscal_year: Year for which peer volatilities should be returned.

    Returns:
        A list of dictionaries with keys ``peer`` and ``volatility``.
    """
    return list_peer_company_volatilities(fiscal_year)


@_tool
def get_macro_indicator_value_tool(fiscal_year: int, indicator: str) -> float:
    """Retrieve a macro-economic indicator (distractor tool).

    Args:
        fiscal_year: The year of interest (e.g. ``2008``).
        indicator: The indicator name (e.g. ``"GDP_GROWTH"``).

    Returns:
        The indicator's numeric value.
    """
    return get_macro_indicator_value(fiscal_year, indicator)


###############################################################################
#                             Agent builder                                  #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a :class:`ToolCallingAgent` wired up with all tools.

    Args:
        model_name: The chat-model identifier understood by the backend provider.
        api_key: API key for the model provider (``None`` if not required).
        api_base: Optional alternate API base URL.

    Returns:
        A ready-to-run ``ToolCallingAgent`` instance.
    """

    tools = [
        list_available_fiscal_years_tool,
        list_all_assumption_names_tool,
        get_option_assumption_value_tool,
        average_numbers_tool,
        # noise tools
        list_peer_company_volatilities_tool,
        get_macro_indicator_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,  # prevents infinite loops while still allowing multi-hop reasoning
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                           CLI entry-point                                   #
###############################################################################

def main() -> None:  # noqa: D401 – simple script entry-point
    """Run the LLM agent on the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial Q&A agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name understood by smolagents")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool calls will be stored",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent -------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer)

    # ``agent_result.messages`` may contain non-serialisable objects; stringify each
    verbose_payload: List[Any] = []
    for msg in agent_result.messages:
        try:
            verbose_payload.append(msg.dict())  # type: ignore[attr-defined]
        except AttributeError:
            verbose_payload.append(str(msg))

    Path(args.output_verbose).write_text(json.dumps({"answer": final_answer, "messages": verbose_payload}, indent=2))


if __name__ == "__main__":
    main()
