import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for running the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tools (imported from our augmented tool module)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_period_names,
    list_obligation_types,
    get_obligation_amount,
    get_sublease_income,
    # Distractor tools – still exposed so the agent may choose them
    list_misc_income_categories,
    get_misc_income,
)

# ---------------------------------------------------------------------------
# Wrap each domain function with @tool so the LLM can call them.  IMPORTANT:
#   smolagents parses the *docstring* to build a JSON schema, therefore every
#   parameter must be documented inside the docstring.  Omitting a parameter
#   description causes a DocstringParsingException.  We add minimal but valid
#   "Args:" sections for every argument to satisfy the parser.
# ---------------------------------------------------------------------------

@make_tool
def list_all_period_names_tool() -> List[str]:
    """Return an ordered list of all reporting period names in the database."""
    return list_all_period_names()


@make_tool
def list_obligation_types_tool(period_name: str) -> List[str]:
    """List every obligation type recorded for the specified period.

    Args:
        period_name: The textual name of the reporting period (e.g. "2008").
    """
    return list_obligation_types(period_name)


@make_tool
def get_obligation_amount_tool(period_name: str, obligation_type: str) -> float:
    """Return the monetary amount (in millions) for the given obligation.

    Args:
        period_name: The textual name of the reporting period (e.g. "2010").
        obligation_type: The obligation type to retrieve (e.g. "rent").
    """
    return get_obligation_amount(period_name, obligation_type)


@make_tool
def get_sublease_income_tool(period_name: str) -> float:
    """Return the sub-lease rental income for a period.

    Args:
        period_name: The textual name of the reporting period.
    """
    return get_sublease_income(period_name)

# ---------------------------  Distractor tools  --------------------------- #

@make_tool
def list_misc_income_categories_tool(period_name: str) -> List[str]:
    """List miscellaneous income categories for the chosen period.

    Args:
        period_name: The textual name of the reporting period.
    """
    return list_misc_income_categories(period_name)


@make_tool
def get_misc_income_tool(period_name: str, category: str) -> float:
    """Return the misc-income amount for a category within the period.

    Args:
        period_name: The textual name of the reporting period.
        category:     The miscellaneous income category (e.g. "parking").
    """
    return get_misc_income(period_name, category)


# The list of Tool objects exposed to the agent
TOOLS = [
    list_all_period_names_tool,
    list_obligation_types_tool,
    get_obligation_amount_tool,
    get_sublease_income_tool,
    # distractors
    list_misc_income_categories_tool,
    get_misc_income_tool,
]


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired up to our tool set."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        model=model,
        tools=TOOLS,
        max_steps=12,           # allow sufficient tool calls
        return_full_result=True,
        verbosity_level=20,     # include reasoning in verbose dump
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(description="Run the financial lease Q&A agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAI API.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed).")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (for Azure / custom deployments).")

    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist the outputs
    Path(args.output).write_text(final_answer)

    # Dump verbose trace for debugging
    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
