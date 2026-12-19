"""Streamlit UI for testing the Financial Advisor multi-agent system.

Run from the project root:
    streamlit run app.py
"""

import asyncio
import os
import uuid
from typing import Any

import streamlit as st
from google.adk.runners import InMemoryRunner
from google.genai import types

from financial_advisor.agent import root_agent
from financial_advisor.config import settings

APP_NAME = "financial_advisor_ui"
USER_ID = "streamlit_user"

SAMPLE_PROMPTS = {
    "Budget Breakdown": (
        "My monthly income is $5,000. My expenses are rent $1,800, "
        "groceries $600, utilities $250, and dining $400. Break down my budget."
    ),
    "Debt Payoff (Avalanche vs Snowball)": (
        "I have a Credit Card ($4,000 at 22% APR, $120 min) and a Car Loan "
        "($8,000 at 6% APR, $250 min). With $200 extra per month, compare "
        "avalanche vs snowball."
    ),
    "Savings Goal Tracking": (
        "I want to save $20,000 for an emergency fund. I already have $6,500 "
        "and can save $450/month. How long will it take?"
    ),
    "Cash Flow Forecast": (
        "Forecast my cash flow for 6 months starting with $3,000, "
        "monthly income $4,500, and monthly expenses $3,400."
    ),
    "Market Insights (Live Search)": (
        "What is the latest news on the S&P 500 and Federal Reserve interest rates?"
    ),
}


def _init_session_state() -> None:
    """Initialize Streamlit session state for chat history and ADK runner."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    if "runner" not in st.session_state:
        st.session_state.runner = InMemoryRunner(agent=root_agent, app_name=APP_NAME)
        st.session_state.adk_session_created = False


def _reset_conversation() -> None:
    """Clear chat history and start a fresh ADK session."""
    st.session_state.messages = []
    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.adk_session_created = False


def _format_chat_markdown(messages: list[dict[str, Any]]) -> str:
    """Format chat history as a downloadable Markdown transcript."""
    lines = ["# Financial Advisor Chat Transcript\n"]
    for msg in messages:
        role = "User" if msg["role"] == "user" else "Financial Advisor"
        lines.append(f"## {role}\n\n{msg['content']}\n")
    return "\n".join(lines)


async def _ensure_adk_session(runner: InMemoryRunner, session_id: str) -> None:
    """Create the ADK in-memory session if it does not exist yet."""
    if not st.session_state.get("adk_session_created", False):
        await runner.session_service.create_session(
            app_name=APP_NAME,
            user_id=USER_ID,
            session_id=session_id,
        )
        st.session_state.adk_session_created = True


async def _run_agent_turn(
    runner: InMemoryRunner,
    session_id: str,
    user_text: str,
) -> tuple[str, list[dict[str, Any]]]:
    """Send a user message to the root agent and collect the final text and trace."""
    await _ensure_adk_session(runner, session_id)

    content = types.Content(
        role="user",
        parts=[types.Part.from_text(text=user_text)],
    )

    response_chunks: list[str] = []
    trace_events: list[dict[str, Any]] = []

    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=session_id,
        new_message=content,
    ):
        author = getattr(event, "author", "unknown")
        event_content = getattr(event, "content", None)
        if not event_content or not getattr(event_content, "parts", None):
            continue

        for part in event_content.parts:
            if getattr(part, "function_call", None):
                fc = part.function_call
                trace_events.append(
                    {
                        "type": "tool_call",
                        "agent": author,
                        "tool": fc.name,
                        "args": dict(fc.args) if fc.args else {},
                    }
                )
            elif getattr(part, "function_response", None):
                fr = part.function_response
                trace_events.append(
                    {
                        "type": "tool_result",
                        "agent": author,
                        "tool": fr.name,
                    }
                )
            elif getattr(part, "text", None) and event.is_final_response():
                response_chunks.append(part.text)
                trace_events.append(
                    {
                        "type": "response",
                        "agent": author,
                    }
                )

    final_text = "\n\n".join(chunk.strip() for chunk in response_chunks if chunk.strip())
    if not final_text:
        final_text = "I didn't generate a response. Please try rephrasing your question."
    return final_text, trace_events


def _render_trace(trace: list[dict[str, Any]]) -> None:
    """Render agent routing and tool call trace in an expandable section."""
    if not trace:
        return
    with st.expander("Agent & Tool Trace", expanded=False):
        for item in trace:
            kind = item.get("type")
            agent = item.get("agent", "unknown")
            if kind == "tool_call":
                st.markdown(f"- **`{agent}`** called `{item['tool']}`")
                if item.get("args"):
                    st.json(item["args"])
            elif kind == "tool_result":
                st.markdown(f"- **`{agent}`** received result from `{item['tool']}`")
            elif kind == "response":
                st.markdown(f"- **`{agent}`** produced final response")


def main() -> None:
    st.set_page_config(
        page_title="Financial Advisor AI",
        page_icon="💰",
        layout="wide",
    )

    _init_session_state()

    with st.sidebar:
        st.title("💰 Financial Advisor AI")
        st.caption(
            "Multi-agent assistant powered by Google ADK & Gemini. "
            "Routes queries between Personal Finance and Market Insights specialists."
        )

        st.divider()

        # API Key configuration
        env_key = os.environ.get("GOOGLE_API_KEY") or settings.google_api_key
        api_key_input = st.text_input(
            "Gemini API Key",
            value="",
            type="password",
            placeholder="Loaded from .env" if env_key else "Enter GOOGLE_API_KEY...",
            help="Optional override for testing. Leave blank to use .env GOOGLE_API_KEY.",
        )
        if api_key_input.strip():
            os.environ["GOOGLE_API_KEY"] = api_key_input.strip()
        elif settings.google_api_key and not os.environ.get("GOOGLE_API_KEY"):
            os.environ["GOOGLE_API_KEY"] = settings.google_api_key

        active_key = os.environ.get("GOOGLE_API_KEY", "")
        if active_key and active_key != "your_gemini_api_key_here":
            st.success("API key configured", icon="✅")
        else:
            st.warning("Set GOOGLE_API_KEY in .env or above to chat.", icon="⚠️")

        show_trace = st.toggle("Show agent & tool trace", value=True)
        st.caption(f"Model: `{settings.model_name}` · Messages: {len(st.session_state.messages)}")

        st.divider()
        st.subheader("Quick Test Prompts")
        selected_prompt: str | None = None
        for label, prompt_text in SAMPLE_PROMPTS.items():
            if st.button(label, use_container_width=True):
                selected_prompt = prompt_text

        st.divider()
        st.download_button(
            "⬇️ Export Chat (.md)",
            data=_format_chat_markdown(st.session_state.messages),
            file_name="financial_advisor_chat.md",
            mime="text/markdown",
            use_container_width=True,
            disabled=not st.session_state.messages,
        )
        if st.button("🗑️ Clear Conversation", use_container_width=True):
            _reset_conversation()
            st.rerun()

        st.caption("For informational purposes only — not licensed financial advice.")

    st.header("Financial Advisor Chat")
    st.caption(
        "Ask about budgeting, debt payoff strategies, savings goals, "
        "cash flow forecasts, or live market news."
    )

    # Show welcome hint when conversation is empty
    if not st.session_state.messages and not selected_prompt:
        st.info(
            "👋 Welcome! Ask a financial question below or pick a **Quick Test Prompt** "
            "from the sidebar to test budgeting, debt payoff, savings goals, cash flow "
            "forecasting, or live market insights."
        )

    # Render chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if show_trace and msg.get("trace"):
                _render_trace(msg["trace"])

    user_input = st.chat_input("Ask a financial question...")
    prompt_to_send = selected_prompt or user_input

    if prompt_to_send:
        active_key = os.environ.get("GOOGLE_API_KEY", "")
        if not active_key or active_key == "your_gemini_api_key_here":
            st.error(
                "Missing `GOOGLE_API_KEY`. Add it to your `.env` file or enter it in the sidebar."
            )
            st.stop()

        st.session_state.messages.append({"role": "user", "content": prompt_to_send})
        with st.chat_message("user"):
            st.markdown(prompt_to_send)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    reply, trace = asyncio.run(
                        _run_agent_turn(
                            st.session_state.runner,
                            st.session_state.session_id,
                            prompt_to_send,
                        )
                    )
                except Exception as exc:
                    reply = f"Error running agent: {exc}"
                    trace = []
                    st.error(reply)
                else:
                    st.markdown(reply)
                    if show_trace and trace:
                        _render_trace(trace)

        st.session_state.messages.append(
            {"role": "assistant", "content": reply, "trace": trace}
        )


if __name__ == "__main__":
    main()
