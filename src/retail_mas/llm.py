"""Local Ollama invocation wrapper."""

from __future__ import annotations

from typing import Optional

from retail_mas.config import AppConfig


def invoke_local_model(
    *,
    model_name: str,
    system_prompt: str,
    user_prompt: str,
    config: AppConfig,
    fallback_text: Optional[str] = None,
) -> str:
    """Invoke a local Ollama model through LangChain.

    Args:
        model_name: Ollama model tag, for example `gemma2:2b`.
        system_prompt: System/developer instruction for the agent.
        user_prompt: Task-specific user message.
        config: Runtime configuration.
        fallback_text: Deterministic text returned only when fallback mode is enabled.

    Returns:
        The model response content, or `fallback_text` when `ALLOW_LLM_FALLBACK=true`.

    Raises:
        RuntimeError: If Ollama invocation fails and fallback mode is disabled.
    """

    if config.allow_llm_fallback:
        return fallback_text or "{}"

    try:
        from langchain_core.messages import HumanMessage, SystemMessage
        from langchain_ollama import ChatOllama
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise RuntimeError(
            "LangChain/Ollama dependencies are missing. Run `pip install -r requirements.txt`."
        ) from exc

    try:
        llm = ChatOllama(
            model=model_name,
            base_url=config.ollama_base_url,
            temperature=config.temperature,
        )
        response = llm.invoke([SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)])
        return str(response.content)
    except Exception as exc:  # pragma: no cover - integration failure path
        raise RuntimeError(
            f"Failed to invoke local Ollama model '{model_name}'. Ensure `ollama serve` is running "
            f"and `ollama pull {model_name}` has completed. Original error: {exc}"
        ) from exc
