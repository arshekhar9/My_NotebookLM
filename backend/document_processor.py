import os
import re
from typing import Tuple, List


class DocumentProcessor:
    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 100):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def extract_text(self, file_path: str, filename: str) -> str:
        ext = os.path.splitext(filename)[1].lower()
        if ext == ".pdf":
            return self._extract_pdf(file_path)
        elif ext == ".pptx":
            return self._extract_pptx(file_path)
        elif ext == ".ppt":
            raise ValueError(
                "Legacy .ppt format is not supported. Please convert your file to .pptx and try again."
            )
        elif ext == ".docx":
            return self._extract_docx(file_path)
        elif ext == ".doc":
            raise ValueError(
                "Legacy .doc format is not supported. Please convert your file to .docx and try again."
            )
        else:
            raise ValueError(f"Unsupported file format: {ext}")

    def _extract_pdf(self, file_path: str) -> str:
        from pypdf import PdfReader
        reader = PdfReader(file_path)
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text.strip())
        return "\n\n".join(pages)

    def _extract_pptx(self, file_path: str) -> str:
        from pptx import Presentation
        prs = Presentation(file_path)
        slides = []
        for i, slide in enumerate(prs.slides, start=1):
            parts = [f"Slide {i}:"]
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        text = para.text.strip()
                        if text:
                            parts.append(text)
            try:
                if slide.has_notes_slide:
                    notes_tf = slide.notes_slide.notes_text_frame
                    notes_text = notes_tf.text.strip()
                    if notes_text:
                        parts.append(f"[Notes: {notes_text}]")
            except Exception:
                pass
            if len(parts) > 1:
                slides.append("\n".join(parts))
        return "\n\n".join(slides)

    def _extract_docx(self, file_path: str) -> str:
        import docx
        doc = docx.Document(file_path)
        parts = []
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                parts.append(text)
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        return "\n".join(parts)

    def chunk_text(self, text: str) -> List[str]:
        text = re.sub(r'\s+', ' ', text).strip()
        if not text:
            return []

        sentence_pattern = r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\!|\?)\s+(?=[A-Z])'
        sentences = re.split(sentence_pattern, text)
        sentences = [s.strip() for s in sentences if s.strip()]

        if not sentences:
            return [text] if text else []

        chunks = []
        current_sentences = []
        current_length = 0

        for sentence in sentences:
            sentence_len = len(sentence)
            if current_length + sentence_len > self.chunk_size and current_sentences:
                chunk = ' '.join(current_sentences)
                chunks.append(chunk)
                overlap_sentences = []
                overlap_length = 0
                for s in reversed(current_sentences):
                    if overlap_length + len(s) <= self.chunk_overlap:
                        overlap_sentences.insert(0, s)
                        overlap_length += len(s)
                    else:
                        break
                current_sentences = overlap_sentences
                current_length = overlap_length

            current_sentences.append(sentence)
            current_length += sentence_len

        if current_sentences:
            chunks.append(' '.join(current_sentences))

        return chunks

    def process_document(self, file_path: str, filename: str) -> Tuple[str, List[str]]:
        full_text = self.extract_text(file_path, filename)
        if not full_text or len(full_text.strip()) < 50:
            raise ValueError(
                "Could not extract readable text from this document. "
                "If it's a scanned PDF, text extraction is not supported."
            )
        chunks = self.chunk_text(full_text)
        if not chunks:
            chunks = [full_text]
        return full_text, chunks
