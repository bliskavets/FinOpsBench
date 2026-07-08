import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _smol_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required.  Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_contract_id,
    list_years_for_contract,
    find_loss_id,
    get_unrealized_loss_balance,
    get_component_breakdown,
    sum_components,
)

###############################################################################
#  Wrap Python helpers with @tool so that the LLM can invoke them             #
###############################################################################

@_smol_tool
def get_contract_id_tool(contract_type: str) -> int:
    """Return the internal numeric identifier for a derivative contract type.

    Args:
        contract_type: Human readable name (e.g. "interest rate swaps").
    Returns:
        contract_id integer.
    """
    return get_contract_id(contract_type)


@_smol_tool
def list_years_for_contract_tool(contract_id: int) -> List[int]:
    """List fiscal years that have unrealised-loss data for *contract_id*.

    Args:
        contract_id: Identifier obtained via ``get_contract_id_tool``.
    Returns:
        Sorted list of years.
    """
    return list_years_for_contract(contract_id)


@_smol_tool
def find_loss_id_tool(contract_id: int, year: int) -> int:
    """Return *loss_id* for a (contract, year) pair.

    Args:
        contract_id: Numeric contract identifier.
        year: Fiscal year (e.g. 2009).
    Returns:
        loss_id primary-key.
    """
    return find_loss_id(contract_id, year)


@_smol_tool
def get_unrealized_loss_balance_tool(contract_id: int, year: int) -> int:
    """Fetch the AOCI balance (kUSD) for a contract & year.

    Args:
        contract_id: Numeric contract identifier.
        year: Fiscal year.
    Returns:
        Balance in thousands USD.
    """
    return get_unrealized_loss_balance(contract_id, year)


@_smol_tool
def get_component_breakdown_tool(loss_id: int) -> List[Dict[str, Any]]:
    """Get component split for a loss record.  Mostly distractive.

    Args:
        loss_id: Primary-key of ``unrealized_losses`` table.
    Returns:
        List of {component_name, component_kusd} dicts.
    """
    return get_component_breakdown(loss_id)


@_smol_tool
def sum_components_tool(loss_id: int) -> int:
    """Sum component amounts for *loss_id* (should equal yearly balance).

    Args:
        loss_id: Primary-key of the loss record.
    Returns:
        Sum of component_kusd values.
    """
    return sum_components(loss_id)


# Collect Tool objects for the agent
_TOOL_OBJECTS = [
    get_contract_id_tool,
    list_years_for_contract_tool,
    find_loss_id_tool,
    get_unrealized_loss_balance_tool,
    get_component_breakdown_tool,
    sum_components_tool,
]

###############################################################################
# Helper to build an agent instance                                           #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a smolagents ToolCallingAgent wired to our tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=0,
    )


###############################################################################
#  Utility: serialise ChatMessage objects so that json.dumps succeeds         #
###############################################################################

def _serialise_messages(msgs):
    serialised = []
    for m in msgs:
        # Recent versions of smolagents / openai use pydantic-based ChatMessage
        # Try .dict() method; fallback to __dict__; else str().
        for attr in ("dict", "model_dump"):
            if hasattr(m, attr):
                try:
                    serialised.append(getattr(m, attr)())
                    break
                except Exception:
                    pass
        else:
            serialised.append(getattr(m, "__dict__", str(m)))
    return serialised


###############################################################################
#  CLI Entrypoint                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent and save its answer.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning / tool-call trace will be stored",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Shortcut: offline deterministic answer when model == dummy
    if args.model_name.lower() == "dummy":
        from correct_plan_augmented import compute_two_year_total, CONTRACT_TYPE, TARGET_YEARS

        answer_int = compute_two_year_total(CONTRACT_TYPE, TARGET_YEARS)
        verbose_payload = {
            "mode": "offline_dummy",
            "steps": ["Bypassed LLM; used deterministic plan."],
            "answer": answer_int,
        }
    else:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)

        answer_int = agent_result.output.strip()
        verbose_payload = {
            "mode": "live_llm",
            "messages": _serialise_messages(agent_result.messages),
            "answer": answer_int,
        }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(str(answer_int).strip())
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
