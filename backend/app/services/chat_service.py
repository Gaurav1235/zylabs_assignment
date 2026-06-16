import json

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.services.llm import get_chat_model

SYSTEM_TEMPLATE = """You are an AI research copilot helping a seller prepare for a \
meeting with {company_name}. You have already produced the research briefing below; \
use it as your primary source of truth when answering follow-up questions.

If the user asks something the briefing doesn't cover, say so honestly rather than \
inventing details, and suggest how they might find out.

RESEARCH BRIEFING (JSON):
{report_json}
"""


def generate_chat_reply(company_name: str, report: dict, history: list[dict], message: str) -> str:
    llm = get_chat_model(temperature=0.3)

    messages = [SystemMessage(content=SYSTEM_TEMPLATE.format(company_name=company_name, report_json=json.dumps(report, indent=2)))]
    for item in history:
        if item["role"] == "user":
            messages.append(HumanMessage(content=item["content"]))
        else:
            messages.append(AIMessage(content=item["content"]))
    messages.append(HumanMessage(content=message))

    response = llm.invoke(messages)
    return response.content
