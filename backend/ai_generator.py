import anthropic
import json
from typing import List, Optional, Dict, Any


class AIGenerator:
    QA_SYSTEM_PROMPT = (
        "You are a helpful assistant answering questions about an uploaded document.\n"
        "You have access to a search tool that retrieves relevant passages from the document.\n"
        "Use the search tool when the question requires specific information from the document.\n"
        "Keep answers concise, accurate, and grounded in the document content.\n"
        "Do not fabricate information not present in the document."
    )

    SUMMARY_SYSTEM_PROMPT = (
        "You are a document summarization assistant.\n"
        "Produce a clear, concise summary of the provided document content.\n"
        "The summary MUST be 300 words or fewer.\n"
        "Structure: 2-3 sentence overview, then key points as a brief bulleted list.\n"
        "Do not pad with filler sentences."
    )

    def __init__(self, api_key: str, model: str, summary_max_tokens: int = 500):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.summary_max_tokens = summary_max_tokens
        self.base_params = {
            "model": self.model,
            "temperature": 0,
            "max_tokens": 800,
        }

    def generate_summary(self, full_text: str) -> str:
        text_to_summarize = full_text[:8000]
        response = self.client.messages.create(
            model=self.model,
            temperature=0,
            max_tokens=self.summary_max_tokens,
            system=self.SUMMARY_SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f"Summarize the following document in 300 words or fewer:\n\n{text_to_summarize}",
                }
            ],
        )
        return response.content[0].text

    INFOGRAPHIC_SYSTEM_PROMPT = (
        "You are a document analysis assistant. Extract structured information from the document "
        "and return it as valid JSON only — no explanation, no markdown, no code fences.\n"
        "Return exactly this JSON shape:\n"
        '{"title": "...", "document_type": "...", "main_topic": "...", '
        '"key_themes": [{"emoji": "...", "title": "...", "description": "..."}], '
        '"key_facts": ["...", "..."], "takeaway": "..."}\n'
        "Rules:\n"
        "- title: the document's actual title or best inferred title (max 10 words)\n"
        "- document_type: one of Report, Research Paper, Presentation, Article, Manual, Proposal, Other\n"
        "- main_topic: one sentence describing what the document is about\n"
        "- key_themes: exactly 3 items; emoji must be a single relevant emoji\n"
        "- key_facts: exactly 5 specific, concrete facts or findings from the document\n"
        "- takeaway: the single most important insight (one sentence)\n"
        "Output ONLY the JSON object."
    )

    def generate_infographic_data(self, full_text: str) -> Dict[str, Any]:
        text = full_text[:8000]
        response = self.client.messages.create(
            model=self.model,
            temperature=0,
            max_tokens=600,
            system=self.INFOGRAPHIC_SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f"Analyze this document and return the JSON infographic data:\n\n{text}",
                }
            ],
        )
        raw = response.content[0].text.strip()
        # Strip accidental markdown fences if model adds them
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw.strip())

    def generate_response(
        self,
        query: str,
        conversation_history: Optional[str],
        tools: Optional[List],
        tool_manager,
    ) -> str:
        system = self.QA_SYSTEM_PROMPT
        if conversation_history:
            system += f"\n\nConversation history:\n{conversation_history}"

        messages = [{"role": "user", "content": query}]

        params = {**self.base_params, "system": system, "messages": messages}
        if tools:
            params["tools"] = tools
            params["tool_choice"] = {"type": "auto"}

        response = self.client.messages.create(**params)

        if response.stop_reason == "tool_use":
            return self._handle_tool_execution(response, params, tool_manager)

        return response.content[0].text

    def _handle_tool_execution(
        self, initial_response, base_params: Dict[str, Any], tool_manager
    ) -> str:
        messages = list(base_params["messages"])
        assistant_message = {"role": "assistant", "content": initial_response.content}
        messages.append(assistant_message)

        tool_results = []
        for block in initial_response.content:
            if block.type == "tool_use":
                result = tool_manager.execute_tool(block.name, **block.input)
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    }
                )

        messages.append({"role": "user", "content": tool_results})

        final_params = {**base_params, "messages": messages}
        final_params.pop("tools", None)
        final_params.pop("tool_choice", None)

        final_response = self.client.messages.create(**final_params)
        return final_response.content[0].text
