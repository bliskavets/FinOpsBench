import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – the evaluation environment must provide *smolagents*.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – handled by evaluation harness
    raise ImportError(
        "The 'smolagents' Python package must be installed in the runtime "
        "environment.  Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – import the BUSINESS tools implemented earlier in
# tools_augmented.py and wrap them so *smolagents* can discover / route calls.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_jurisdictions,
    get_total_period_label,
    get_period_id,
    get_nol_amount,
    add_numbers,
    # Decoy / distraction tools – deliberately exposed to enlarge the search
    # space an autonomous agent must navigate.
    get_tax_credit_amount,
    get_glossary_definition,
)

###############################################################################
# Tool wrappers – convert bare functions into *smolagents* `Tool` objects.    #
###############################################################################


@_make_tool
def list_jurisdictions_tool() -> List[str]:
    """Return every jurisdiction name that exists in the database.

    Returns:
        A list of jurisdiction full-names (e.g. ["federal", "state", ...]).
    """

    return list_jurisdictions()


@_make_tool
def get_total_period_label_tool() -> str:
    """Return the label that represents the grand-total period (e.g. "total").

    Returns:
        The period label for the overall totals row.
    """

    return get_total_period_label()


@_make_tool
def get_period_id_tool(label: str) -> int:
    """Translate a period *label* into its internal surrogate key.

    Args:
        label: Human-readable period label such as "2016-2020" or "total".

    Returns:
        The primary-key integer ID used internally by the database.
    """

    return get_period_id(label)


@_make_tool
def get_nol_amount_tool(period_id: int, jurisdiction_full_name: str) -> int:
    """Return the NOL amount for a given period / jurisdiction combination.

    Args:
        period_id: The surrogate key that identifies the reporting period.
        jurisdiction_full_name: The jurisdiction name (e.g. "federal").

    Returns:
        Net operating loss amount (integer, thousands of USD).
    """

    return get_nol_amount(period_id, jurisdiction_full_name)


@_make_tool
def add_numbers_tool(numbers: List[int]) -> int:
    """Return the arithmetic sum of *numbers*.

    Args:
        numbers: A list of integers to be added together.

    Returns:
        The sum of the provided integers.
    """

    return add_numbers(numbers)

###############################################################################
# Noise / supplementary tools – exposed but **not required** for the answer  #
###############################################################################


@_make_tool
def get_tax_credit_amount_tool(period_label: str, credit_type: str) -> int:
    """Return tax-credit carry-forward amounts (irrelevant to NOL question).

    Args:
        period_label: Period label such as "2016-2020".
        credit_type: Type of tax credit (e.g. "R&D").

    Returns:
        Amount of the specified tax credit carry-forward.
    """

    return get_tax_credit_amount(period_label, credit_type)


@_make_tool
def get_glossary_definition_tool(term: str) -> str:
    """Return the glossary definition for *term* (purely informational).

    Args:
        term: Glossary term (e.g. "NOL").

    Returns:
        The textual definition of the term.
    """

    return get_glossary_definition(term)


###############################################################################
# Helper to build the ToolCallingAgent wired to an OpenAI-compatible chat LLM #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Assemble and return a `ToolCallingAgent` with all tool wrappers bound."""

    tool_objects = [
        list_jurisdictions_tool,
        get_total_period_label_tool,
        get_period_id_tool,
        get_nol_amount_tool,
        add_numbers_tool,
        # Decoy tools -------------------------------------------------------
        get_tax_credit_amount_tool,
        get_glossary_definition_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # generous limit to avoid infinite loops
        verbosity_level=20,    # expose reasoning & tool calls in verbose log
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI – glue everything together so the evaluation harness can invoke agent  #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the NOL-calculation agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file storing the full agent result (reasoning, tool calls)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional, for azure / oss gateways)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent --------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist results ----------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Store verbose result as JSON for easier debugging.
    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
