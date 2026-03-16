from abc import ABC, abstractmethod
from typing import Dict, Any, List


class Tool(ABC):
    @abstractmethod
    def get_tool_definition(self) -> Dict[str, Any]:
        pass

    @abstractmethod
    def execute(self, **kwargs) -> str:
        pass


class DocumentSearchTool(Tool):
    def __init__(self, vector_store):
        self.store = vector_store
        self.last_sources: List[Dict[str, Any]] = []

    def get_tool_definition(self) -> Dict[str, Any]:
        return {
            "name": "search_document",
            "description": "Search the uploaded document for relevant passages that help answer the user's question.",
            "input_schema": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query to find relevant passages in the document.",
                    }
                },
                "required": ["query"],
            },
        }

    def execute(self, query: str) -> str:
        results = self.store.search(query)
        if results.is_empty():
            self.last_sources = []
            return "No relevant content found in the document."
        return self._format_results(results)

    def _format_results(self, results) -> str:
        self.last_sources = []
        parts = []
        for i, (doc, meta) in enumerate(zip(results.documents, results.metadata), start=1):
            parts.append(f"[Passage {i}]\n{doc}")
            self.last_sources.append(
                {"text": f"Passage {i}", "chunk_index": meta.get("chunk_index", i - 1)}
            )
        return "\n\n".join(parts)


class ToolManager:
    def __init__(self):
        self._tools: Dict[str, Tool] = {}

    def register_tool(self, tool: Tool):
        definition = tool.get_tool_definition()
        self._tools[definition["name"]] = tool

    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        return [t.get_tool_definition() for t in self._tools.values()]

    def execute_tool(self, tool_name: str, **kwargs) -> str:
        tool = self._tools.get(tool_name)
        if not tool:
            return f"Tool '{tool_name}' not found."
        return tool.execute(**kwargs)

    def get_last_sources(self) -> List[Dict[str, Any]]:
        sources = []
        for tool in self._tools.values():
            if hasattr(tool, "last_sources"):
                sources.extend(tool.last_sources)
        return sources

    def reset_sources(self):
        for tool in self._tools.values():
            if hasattr(tool, "last_sources"):
                tool.last_sources = []
