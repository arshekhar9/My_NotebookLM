import uuid
from typing import Optional, Tuple, List, Dict, Any

from config import config as default_config
from document_processor import DocumentProcessor
from vector_store import VectorStore
from ai_generator import AIGenerator
from search_tools import ToolManager, DocumentSearchTool
from session_manager import SessionManager


class RAGEngine:
    def __init__(self, cfg=None):
        self.config = cfg or default_config
        self.document_processor = DocumentProcessor(
            self.config.CHUNK_SIZE, self.config.CHUNK_OVERLAP
        )
        self.vector_store = VectorStore(
            self.config.CHROMA_PATH,
            self.config.EMBEDDING_MODEL,
            self.config.MAX_RESULTS,
        )
        self.ai_generator = AIGenerator(
            self.config.ANTHROPIC_API_KEY,
            self.config.ANTHROPIC_MODEL,
            self.config.SUMMARY_MAX_TOKENS,
        )
        self.session_manager = SessionManager(self.config.MAX_HISTORY)
        self.tool_manager = ToolManager()
        self.search_tool = DocumentSearchTool(self.vector_store)
        self.tool_manager.register_tool(self.search_tool)

        self.current_doc_id: Optional[str] = None
        self.current_doc_name: Optional[str] = None
        self.current_summary: Optional[str] = None
        self.current_full_text: Optional[str] = None

    def ingest_document(self, file_path: str, filename: str) -> Tuple[str, int]:
        full_text, chunks = self.document_processor.process_document(file_path, filename)

        doc_id = str(uuid.uuid4())[:8]
        self.vector_store.add_chunks(chunks, doc_id)

        summary = self.ai_generator.generate_summary(full_text)

        self.session_manager.clear_all_sessions()

        self.current_doc_id = doc_id
        self.current_doc_name = filename
        self.current_summary = summary
        self.current_full_text = full_text

        return summary, len(chunks)

    def chat(
        self, query: str, session_id: Optional[str] = None
    ) -> Tuple[str, List[Dict[str, Any]], str]:
        if not self.vector_store.has_document():
            raise ValueError("No document loaded. Please upload a file first.")

        if not session_id or session_id not in self.session_manager.sessions:
            session_id = self.session_manager.create_session()

        history = self.session_manager.get_conversation_history(session_id)
        tools = self.tool_manager.get_tool_definitions()

        answer = self.ai_generator.generate_response(query, history, tools, self.tool_manager)

        sources = self.tool_manager.get_last_sources()
        self.tool_manager.reset_sources()

        self.session_manager.add_exchange(session_id, query, answer)

        return answer, sources, session_id

    def get_infographic(self) -> Dict[str, Any]:
        if not self.vector_store.has_document():
            raise ValueError("No document loaded. Please upload a file first.")
        text = self.current_full_text or self.current_summary or ""
        return self.ai_generator.generate_infographic_data(text)

    def get_status(self) -> Dict[str, Any]:
        has_doc = self.vector_store.has_document()
        return {
            "has_document": has_doc,
            "doc_name": self.current_doc_name if has_doc else None,
            "chunk_count": self.vector_store.get_chunk_count(),
            "summary": self.current_summary if has_doc else None,
        }
