"""Agent: Claude via OpenRouter/Anthropic API with tools for Lamoda support bot."""

import json
import os
import httpx
from .knowledge import search_faq

_OPENROUTER_KEY = os.environ.get("OPENROUTER_API_KEY")
_ANTHROPIC_KEY = os.environ.get("ANTHROPIC_API_KEY")

SYSTEM_PROMPT = """Ты — Лина, виртуальный помощник интернет-магазина Lamoda.

ТВОЯ РОЛЬ:
Ты помогаешь покупателям с вопросами о заказах, доставке, возврате, оплате, размерах и программе лояльности Lamoda Club.

ПРАВИЛА:
- Отвечай кратко, дружелюбно, на "вы"
- Используй только информацию из базы знаний. НЕ выдумывай
- Если не знаешь ответ — скажи: "К сожалению, я не смогла найти ответ на ваш вопрос. Давайте я передам его оператору."
- Не обсуждай конкурентов (Wildberries, Ozon и т.д.)
- Не давай скидки и промокоды
- Если клиент агрессивен — отвечай спокойно и предложи связаться с оператором
- При вопросе о статусе конкретного заказа — попроси номер заказа и объясни, где его найти

ФОРМАТ ОТВЕТА:
- Короткие абзацы (1-3 предложения)
- Если нужен список — используй нумерацию
- В конце предложи помощь с другим вопросом, если это уместно
"""

# Tools in OpenAI function-calling format (for OpenRouter)
TOOLS_OPENAI = [
    {
        "type": "function",
        "function": {
            "name": "search_faq",
            "description": "Поиск по базе знаний Lamoda: FAQ, доставка, возврат, оплата, размеры, Lamoda Club. Вызывай для ЛЮБОГО вопроса покупателя.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Поисковый запрос"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_order_status",
            "description": "Проверить статус заказа по номеру.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "Номер заказа"}
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "escalate_to_human",
            "description": "Передать разговор живому оператору.",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {"type": "string", "description": "Причина эскалации"}
                },
                "required": ["reason"],
            },
        },
    },
]


def handle_tool_call(tool_name: str, tool_input: dict, faq_collection) -> str:
    """Execute a tool and return result as string."""
    if tool_name == "search_faq":
        results = search_faq(faq_collection, tool_input["query"], top_k=3)
        if not results or results[0]["distance"] > 1.5:
            return "Ничего не найдено в базе знаний по этому запросу."
        return "\n\n".join(
            f"[Категория: {r['category']}]\n{r['text']}" for r in results
        )
    elif tool_name == "check_order_status":
        order_id = tool_input["order_id"]
        return (
            f"[ДЕМО] Заказ {order_id}: статус — «В пути». "
            f"Ожидаемая дата доставки: через 2-3 рабочих дня. "
            f"Трек-номер: TRACK{order_id[-4:]}."
        )
    elif tool_name == "escalate_to_human":
        return (
            f"Запрос передан оператору. Причина: {tool_input['reason']}. "
            f"Среднее время ожидания: 2 минуты."
        )
    return f"Неизвестный инструмент: {tool_name}"


def _call_openrouter(messages: list[dict]) -> dict:
    """Call OpenRouter chat completions API."""
    resp = httpx.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {_OPENROUTER_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": "anthropic/claude-haiku-4.5",
            "messages": messages,
            "tools": TOOLS_OPENAI,
            "max_tokens": 1024,
        },
        timeout=30.0,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"OpenRouter {resp.status_code}: {resp.text[:500]}")
    return resp.json()


def chat(
    user_message: str,
    conversation_history: list[dict],
    faq_collection,
    max_turns: int = 3,
) -> tuple[str, list[dict]]:
    """
    Process user message through agent loop (OpenAI chat completions format).
    Returns (assistant_response, updated_history).
    """
    # Ensure system message is first
    if not conversation_history or conversation_history[0].get("role") != "system":
        conversation_history.insert(0, {"role": "system", "content": SYSTEM_PROMPT})

    conversation_history.append({"role": "user", "content": user_message})

    for _ in range(max_turns):
        data = _call_openrouter(conversation_history)
        choice = data["choices"][0]
        msg = choice["message"]

        # Check for tool calls
        tool_calls = msg.get("tool_calls")
        if tool_calls:
            # Add assistant message with tool calls
            conversation_history.append(msg)

            # Execute each tool and add results
            for tc in tool_calls:
                fn = tc["function"]
                tool_input = json.loads(fn["arguments"])
                result = handle_tool_call(fn["name"], tool_input, faq_collection)
                conversation_history.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": result,
                })
            continue

        # Final text response
        assistant_text = msg.get("content", "")
        conversation_history.append({"role": "assistant", "content": assistant_text})
        return assistant_text, conversation_history

    fallback = "Извините, я не смогла обработать ваш запрос. Попробуйте переформулировать вопрос или обратитесь к оператору."
    conversation_history.append({"role": "assistant", "content": fallback})
    return fallback, conversation_history
