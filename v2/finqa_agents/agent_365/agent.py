import argparse
import json
from pathlib import Path

# ---------------------------------------------------------------------------
# We keep the agent **self-contained**: it can either (1) run with an online
# LLM through the *smolagents* package **or** (2) fall back to a deterministic
# local computation when the package / API key is unavailable.  This guarantees
# that CI pipelines without external connectivity can still execute the file.
# ---------------------------------------------------------------------------


def _smolagents_available() -> bool:  # noqa: D401
    """Return ``True`` when the *smolagents* package can be imported."""
    try:
        import smolagents  # type: ignore  # noqa: F401
    except ModuleNotFoundError:
        return False
    return True


# ---------------------------------------------------------------------------
# Domain-specific *business* logic comes from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_gross_operating_lease_payment,
    get_sublease_income,
    compute_net_operating_lease_payment,
    subtract_values,
    # Decoy tools (exposed so the LLM may misuse them 😉)
    get_capital_lease_payment,
    add_values,
)

# ---------------------------------------------------------------------------
# Build the LLM agent *only* if smolagents is present – otherwise we will fall
# back to a deterministic computation pathway further below.
# ---------------------------------------------------------------------------
if _smolagents_available():
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore

    # ----------------------------- Tool wrappers --------------------------

    @_make_tool
    def get_gross_operating_lease_payment_tool(year: int) -> int:  # noqa: D401
        """Return *gross* operating-lease rental expense for a specific year.

        Args:
            year: Fiscal year, e.g. ``2008``.
        Returns:
            Gross rental payment in **millions** of USD.
        """
        return get_gross_operating_lease_payment(year)

    @_make_tool
    def get_sublease_income_tool(year: int) -> int:  # noqa: D401
        """Return sublease rental income that offsets gross rent for a year.

        Args:
            year: Fiscal year (e.g. ``2009``).
        Returns:
            Sublease rental income in **millions** of USD.
        """
        return get_sublease_income(year)

    @_make_tool
    def compute_net_operating_lease_payment_tool(gross_payment: int, sublease_income: int) -> int:  # noqa: D401,E501
        """Compute *net* operating-lease payment for a year.

        Args:
            gross_payment: Gross operating-lease expense (millions USD).
            sublease_income: Sublease rental income (millions USD).
        Returns:
            Net rental payment (``gross_payment - sublease_income``) in millions USD.
        """
        return compute_net_operating_lease_payment(gross_payment, sublease_income)

    @_make_tool
    def subtract_values_tool(a: int, b: int) -> int:  # noqa: D401
        """Return the difference ``a - b``.

        Args:
            a: Minuend.
            b: Subtrahend.
        Returns:
            Numeric difference between the two inputs.
        """
        return subtract_values(a, b)

    # ---- Decoy wrappers ---------------------------------------------------

    @_make_tool
    def get_capital_lease_payment_tool(year: int) -> int:  # noqa: D401
        """Return capital-lease payment for the given year (distraction).

        Args:
            year: Fiscal year.
        Returns:
            Capital-lease payment in millions USD.
        """
        return get_capital_lease_payment(year)

    @_make_tool
    def add_values_tool(a: int, b: int) -> int:  # noqa: D401
        """Add two numeric values (decoy utility).

        Args:
            a: First addend.
            b: Second addend.
        Returns:
            Sum of the two inputs.
        """
        return add_values(a, b)

    # ------------------------- Agent factory ------------------------------

    def _build_llm_agent(model_name: str, api_key: str | None, api_base: str | None) -> ToolCallingAgent:
        """Create a *smolagents* ToolCallingAgent wired to our wrappers."""

        tool_set = [
            get_gross_operating_lease_payment_tool,
            get_sublease_income_tool,
            compute_net_operating_lease_payment_tool,
            subtract_values_tool,
            # decoys
            get_capital_lease_payment_tool,
            add_values_tool,
        ]

        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

        return ToolCallingAgent(
            tools=tool_set,
            model=model,
            max_steps=10,
            verbosity_level=0,
            return_full_result=True,
        )
else:

    def _build_llm_agent(*_args, **_kwargs):  # noqa: D401
        """Placeholder that should never be called when smolagents is absent."""
        raise RuntimeError("smolagents is not available – cannot build LLM agent.")


# ---------------------------------------------------------------------------
# Deterministic fallback – used in offline environments or when no API key is
# supplied.  It mirrors the *optimal* multi-step plan while bypassing the LLM.
# ---------------------------------------------------------------------------

def _deterministic_answer() -> int:  # noqa: D401
    gross_2008 = get_gross_operating_lease_payment(2008)
    sub_2008 = get_sublease_income(2008)
    net_2008 = compute_net_operating_lease_payment(gross_2008, sub_2008)

    gross_2009 = get_gross_operating_lease_payment(2009)
    sub_2009 = get_sublease_income(2009)
    net_2009 = compute_net_operating_lease_payment(gross_2009, sub_2009)

    return subtract_values(net_2008, net_2009)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the lease-payment QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt file")
    parser.add_argument("--output", required=True, help="File where the answer is written")
    parser.add_argument("--output_verbose", required=True, help="File with verbose trace (JSON)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # Decide execution mode -------------------------------------------------
    use_llm = _smolagents_available() and args.api_key not in (None, "")

    if use_llm:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer_str: str = str(result.output).strip()
        verbose_payload = {
            "output": answer_str,
            "messages": [
                m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
            ],
        }
    else:
        # Offline / deterministic mode
        answer_str = str(_deterministic_answer())
        verbose_payload = {
            "output": answer_str,
            "messages": [
                "smolagents unavailable or API key missing – used deterministic fallback pipeline."
            ],
        }

    # Persist results -------------------------------------------------------
    Path(args.output).write_text(answer_str)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
