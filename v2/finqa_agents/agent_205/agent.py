import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 1. Third-party dependency: smolagents – the lightweight tool-calling agent
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as smol_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluation infra provides it
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n        `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# 2. Domain-specific helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_period_labels,
    list_award_type_names,
    get_fair_value,
    sum_fair_values,
    calculate_percentage_change,
    get_total_stock_option_value,
    count_noise_transactions,
)

###############################################################################
# 3. Wrap each helper with smolagents' @tool decorator so the LLM can call it #
###############################################################################

@smol_tool
def list_fiscal_period_labels_tool() -> List[str]:
    """Return all fiscal-period labels stored in the finance database."""

    return list_fiscal_period_labels()


@smol_tool
def list_award_type_names_tool() -> List[str]:
    """Return all award-type names stored in the finance database."""

    return list_award_type_names()


@smol_tool
def get_fair_value_tool(period_label: str, award_type_name: str) -> float:
    """Return the fair value (in millions USD) for a specific period/award combo.

    Args:
        period_label: The *label* of the fiscal period (e.g. "2017").
        award_type_name: The name of the award type (e.g. "restricted stock").

    Returns:
        Fair-value amount expressed in millions of US dollars.
    """

    return get_fair_value(period_label, award_type_name)


@smol_tool
def sum_fair_values_tool(period_label: str, award_type_names: List[str]) -> float:
    """Return the sum of fair-value amounts for several award types in a period.

    Args:
        period_label: Fiscal-period label for which to aggregate (e.g. "2017").
        award_type_names: A list of award-type names whose figures should be
            added together.

    Returns:
        The total fair-value (millions USD) for the specified combination.
    """

    return sum_fair_values(period_label, award_type_names)


@smol_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> str:
    """Calculate percentage change from *old_value* to *new_value*.

    Args:
        new_value: The newer / numerator value.
        old_value: The older / denominator value.

    Returns:
        Percentage change rounded to the nearest whole percent, expressed as a
        string with a trailing "%" sign (e.g. "69%", "-12%").
    """

    return calculate_percentage_change(new_value, old_value)


# ----------------------  Distractor / optional tools  -----------------------

@smol_tool
def get_total_stock_option_value_tool(period_label: str) -> float:
    """Return the stock-option fair value (millions USD) for a period.

    Args:
        period_label: Fiscal-period label (e.g. "2017").

    Returns:
        Fair-value of stock-option awards in millions USD.  *Not required* for
        solving the target question – included purely as a distraction.
    """

    return get_total_stock_option_value(period_label)


@smol_tool
def count_noise_transactions_tool() -> int:
    """Return the number of rows in the large, irrelevant transactions table.

    Returns:
        Integer count of rows in *noise_transactions*.  This information is
        useless for the target task and exists only to enlarge the tool space.
    """

    return count_noise_transactions()


###############################################################################
# 4. Helper to assemble a ToolCallingAgent instance with our tool wrappers    #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to every tool defined above."""

    tool_objects: List[Tool] = [
        list_fiscal_period_labels_tool,
        list_award_type_names_tool,
        get_fair_value_tool,
        sum_fair_values_tool,
        calculate_percentage_change_tool,
        get_total_stock_option_value_tool,  # distractor
        count_noise_transactions_tool,      # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # optimal path takes ~5 steps – we allow extra.
        verbosity_level=20,    # include intermediate reasoning in verbose log.
        return_full_result=True,
    )
    return agent


###############################################################################
# 5. CLI entry-point executed by the evaluation harness                      #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-QA tool-calling agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent's reasoning & tool-call history",
    )

    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read the system prompt                                           
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build and run the agent                                          
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)
    answer_text: str = agent_result.output.strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs                                                  
    # ---------------------------------------------------------------------
    Path(args.output).write_text(answer_text)

    verbose_payload = {
        "answer": answer_text,
        "messages": agent_result.messages,  # ChatMessage objects are JSON-serialisable via smolagents
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
