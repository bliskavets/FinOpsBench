import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel

try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package must be installed in the execution "
        "environment.  Install it with `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific Python helpers imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_effect_type_id,
    get_year_id,
    get_effect_value_by_ids,
    get_annual_effect_value,
    compute_absolute_change,
    compute_percentage_change,
    get_quarterly_average,
    list_available_effect_codes,
    get_macro_indicator,
)

###############################################################################
# Tool wrappers – every helper function needs a *complete* docstring so that  #
# smolagents can generate a JSON schema from the signature & docstring.       #
###############################################################################


@_make_tool
def get_effect_type_id_tool(effect_code: str) -> int:
    """Return the internal numeric ID for a given *effect_code*.

    Args:
        effect_code (str): The textual identifier that appears in the SEC table, 
            e.g. "effects_foreign_ops_tax_credits".

    Returns:
        int: Surrogate primary-key ID used inside the database.
    """
    return get_effect_type_id(effect_code)


@_make_tool
def get_year_id_tool(calendar_year: int) -> int:
    """Translate a calendar year into its surrogate key stored in the DB.

    Args:
        calendar_year (int): A four-digit year such as 2006.

    Returns:
        int: The corresponding primary-key ID from the *years* table.
    """
    return get_year_id(calendar_year)


@_make_tool
def get_effect_value_by_ids_tool(effect_type_id: int, year_id: int, metric: str = "annual") -> float:
    """Fetch a numeric value from the *effect_values* table using foreign keys.

    Args:
        effect_type_id (int): ID obtained from ``get_effect_type_id_tool``.
        year_id (int): ID obtained from ``get_year_id_tool``.
        metric (str, optional): The metric name – default is "annual".  Leave
            unchanged for this task.

    Returns:
        float: The stored numeric amount.
    """
    return get_effect_value_by_ids(effect_type_id, year_id, metric)


@_make_tool
def get_annual_effect_value_tool(effect_code: str, year: int) -> float:
    """Convenience wrapper that returns *annual* value for an effect/year.

    Args:
        effect_code (str): Code such as "effects_foreign_ops_tax_credits".
        year (int): Calendar year, e.g. 2004.

    Returns:
        float: The annual metric for that code & year.
    """
    return get_annual_effect_value(effect_code, year)


@_make_tool
def compute_absolute_change_tool(new_value: float, old_value: float) -> float:
    """Compute the arithmetic difference between two numbers.

    Args:
        new_value (float): The more recent figure.
        old_value (float): The baseline figure.

    Returns:
        float: ``new_value − old_value``.
    """
    return compute_absolute_change(new_value, old_value)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value (float): The newer data point.
        old_value (float): The older data point.

    Returns:
        float: Percentage change, i.e. ``((new−old)/|old|)*100``.
    """
    return compute_percentage_change(new_value, old_value)

###############################################################################
# Supplementary / decoy tools – not needed for the optimal chain-of-thought   #
###############################################################################

@_make_tool
def get_quarterly_average_tool(effect_code: str, year: int) -> float:
    """Return the arithmetic average of the four quarterly metrics.

    Args:
        effect_code (str): Effect code of interest.
        year (int): Calendar year.

    Returns:
        float: Average of quarterly values.  (Irrelevant to the main task.)
    """
    return get_quarterly_average(effect_code, year)


@_make_tool
def list_available_effect_codes_tool() -> List[str]:
    """List every effect code present in the database.

    Returns:
        List[str]: All effect codes (useful but potentially noisy).
    """
    return list_available_effect_codes()


@_make_tool
def get_macro_indicator_tool(year: int, indicator: str = "gdp") -> float:
    """Retrieve a macro-economic indicator (GDP, CPI, unemployment_rate).

    Args:
        year (int): Calendar year.
        indicator (str, optional): Name of the indicator; default is "gdp".
            Choose from {"gdp", "cpi", "unemployment_rate"}.

    Returns:
        float: The requested macro indicator.  This is a distractor tool.
    """
    return get_macro_indicator(year, indicator)


# ---------------------------------------------------------------------------
# Helper to build an agent wired with every declared tool
# ---------------------------------------------------------------------------

def build_agent(model_name: str = "gpt-3.5-turbo-0613", *, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and return the ToolCallingAgent.

    Args:
        model_name (str): OpenAI model identifier.
        api_key (str, optional): API key if required for the environment.
        api_base (str, optional): Alternate base URL for self-hosted endpoints.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    tools = [
        get_effect_type_id_tool,
        get_year_id_tool,
        get_effect_value_by_ids_tool,
        get_annual_effect_value_tool,
        compute_absolute_change_tool,
        compute_percentage_change_tool,
        # Decoys
        get_quarterly_average_tool,
        list_available_effect_codes_tool,
        get_macro_indicator_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry point – run the agent and save outputs
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the tool-calling LLM agent on the financial QA task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run agent
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_record = {
        "output": final_answer,
        "messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_record, indent=2, default=str))


if __name__ == "__main__":
    main()
