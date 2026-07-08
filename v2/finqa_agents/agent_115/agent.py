import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents  ---------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – expected in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_modification_categories,
    find_modification_ids_by_phrase,
    get_modification_charge,
    compute_ratio,
    get_misc_expense,  # <- distractor – not needed for the optimal solution
)

##############################################################################
# Wrap each raw Python function as a *smolagents* tool                       #
##############################################################################


@_tool
def list_modification_categories_tool() -> List[tuple]:
    """Return every modification category present in the database.

    Returns
    -------
    List[tuple]
        A list where each tuple is ``(mod_id, description)``.
    """
    return list_modification_categories()


@_tool
def find_modification_ids_by_phrase_tool(phrase: str) -> List[int]:
    """Search for modification IDs whose description contains *phrase*.

    Args:
        phrase (str): Case-insensitive search term to match within the description.

    Returns:
        List[int]: A list of matching ``mod_id`` values (may be empty).
    """
    return find_modification_ids_by_phrase(phrase)


@_tool
def get_modification_charge_tool(mod_id: int, fiscal_year: int) -> float:
    """Return the recognised charge (USD millions) for a modification and year.

    Args:
        mod_id (int): Identifier of the modification category.
        fiscal_year (int): The fiscal year for which the charge is requested.

    Returns:
        float: Charge amount in millions of USD.
    """
    return get_modification_charge(mod_id, fiscal_year)


@_tool
def compute_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute ``numerator / denominator`` rounded to two decimals.

    Args:
        numerator (float): Value to be divided.
        denominator (float): Value to divide by (must be non-zero).

    Returns:
        float: Result rounded to two decimal places.
    """
    return compute_ratio(numerator, denominator)


# -----------------------------  Distractor tool  ---------------------------
@_tool
def get_misc_expense_tool(department: str, year: int) -> float:
    """Return miscellaneous expense (USD millions) for a department and year.

    Args:
        department (str): Department name (e.g., "IT").
        year (int): Fiscal year.

    Returns:
        float: Amount in millions of USD.
    """
    return get_misc_expense(department, year)

##############################################################################
# Helper to build a ToolCallingAgent                                        #
##############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent instance."""

    tool_objects = [
        list_modification_categories_tool,
        find_modification_ids_by_phrase_tool,
        get_modification_charge_tool,
        compute_ratio_tool,
        # Distractor – included to enlarge the action space
        get_misc_expense_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,
        verbosity_level=20,  # retain reasoning trace for debugging
        return_full_result=True,
    )

##############################################################################
# CLI entry-point                                                            #
##############################################################################

def main() -> None:  # noqa: D401 – simple CLI runner
    """Run the agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file for the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣ Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣ Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣ Persist outputs
    Path(args.output).write_text(agent_result.output.strip())

    # Serialize messages for easier inspection/debugging
    serialisable_msgs = []
    for m in agent_result.messages:
        if hasattr(m, "to_dict"):
            serialisable_msgs.append(m.to_dict())
        else:
            serialisable_msgs.append(str(m))

    verbose_payload = {
        "output": agent_result.output,
        "messages": serialisable_msgs,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()