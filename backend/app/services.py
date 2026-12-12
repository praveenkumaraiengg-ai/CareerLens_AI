import io
import os
import uuid
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions
from docx import Document
from openai import OpenAI
from pypdf import PdfReader


class CareerLensService:
    """Document ingestion, retrieval, and LLM calls for the CareerLens prototype."""

    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(data_dir / "chroma"))
        self.embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        self.collection = self.client.get_or_create_collection(
            name="career_documents",
            embedding_function=self.embedding_function,
        )
        # This list is intentionally simple for a local demo. A deployed version
        # should store document records in a database so they survive restarts.
        self.documents = []

    def list_documents(self):
        return self.documents

    def _extract_text(self, filename: str, suffix: str, content: bytes) -> str:
        if suffix == ".txt":
            return content.decode("utf-8", errors="replace")
        if suffix == ".pdf":
            reader = PdfReader(io.BytesIO(content))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        if suffix == ".docx":
            doc = Document(io.BytesIO(content))
            return "\n".join(paragraph.text for paragraph in doc.paragraphs)
        raise ValueError("Unsupported file format.")

    @staticmethod
    def _chunks(text: str, size: int = 900, overlap: int = 150):
        cleaned = " ".join(text.split())
        if not cleaned:
            return []
        chunks = []
        start = 0
        while start < len(cleaned):
            end = min(start + size, len(cleaned))
            chunks.append(cleaned[start:end])
            if end == len(cleaned):
                break
            start = end - overlap
        return chunks

    def add_document(self, filename: str, suffix: str, content: bytes, doc_type: str):
        text = self._extract_text(filename, suffix, content)
        chunks = self._chunks(text)
        if not chunks:
            raise ValueError("No readable text was found in this file.")

        document_id = str(uuid.uuid4())
        ids = [f"{document_id}-{index}" for index in range(len(chunks))]
        self.collection.add(
            ids=ids,
            documents=chunks,
            metadatas=[
                {"document_id": document_id, "filename": filename, "doc_type": doc_type}
                for _ in chunks
            ],
        )
        record = {
            "id": document_id,
            "filename": filename,
            "type": doc_type,
            "chunks": len(chunks),
        }
        self.documents.append(record)
        return {"message": "Document added successfully.", "document": record}

    def _retrieve(self, query: str, limit: int = 5):
        if self.collection.count() == 0:
            return []
        result = self.collection.query(query_texts=[query], n_results=min(limit, self.collection.count()))
        docs = result.get("documents") or [[]]
        metadata = result.get("metadatas") or [[]]
        return [
            {"text": text, "source": meta.get("filename", "Uploaded document"),
             "type": meta.get("doc_type", "document")}
            for text, meta in zip(docs[0], metadata[0])
        ]

    @staticmethod
    def _client():
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("Add your OPENAI_API_KEY to backend/.env before using AI features.")
        return OpenAI()

    def _generate(self, system_prompt: str, user_prompt: str):
        response = self._client().chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            temperature=0.2,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content or ""

    def answer_question(self, question: str):
        matches = self._retrieve(question)
        if not matches:
            raise ValueError("Upload a resume or job description before asking questions.")
        context = "\n\n".join(
            f"[{item['type']} | {item['source']}]\n{item['text']}" for item in matches
        )
        answer = self._generate(
            "You are CareerLens, a practical career assistant. Use the supplied document "
            "context. If the answer is not in the context, say so clearly. Do not invent "
            "experience, skills, qualifications, or achievements. Keep the answer useful "
            "and easy to understand.",
            f"Document context:\n{context}\n\nUser question:\n{question}",
        )
        return {
            "answer": answer,
            "sources": list(dict.fromkeys(item["source"] for item in matches)),
        }

    def analyze_match(self):
        resume = self._retrieve("candidate resume skills experience projects education", limit=5)
        job = self._retrieve("job description responsibilities required skills qualifications", limit=5)
        resume_context = "\n\n".join(x["text"] for x in resume)
        job_context = "\n\n".join(x["text"] for x in job)
        if not resume_context or not job_context:
            raise ValueError("Upload both a resume and a job description before running the analysis.")

        report = self._generate(
            "You are a careful career analyst. Compare only the evidence in the supplied "
            "resume and job description. Do not invent facts. Separate confirmed matches "
            "from missing or unclear evidence. A match score is an approximate qualitative "
            "estimate, not a validated hiring prediction. Return clear headings.",
            f"Review this resume:\n{resume_context}\n\n"
            f"Compare it with this job description:\n{job_context}\n\n"
            "Provide: overall fit (with a clearly labelled approximate score), matching "
            "skills, gaps, relevant experience, and specific resume improvements.",
        )
        return {"analysis": report, "note": "The score is an AI-generated estimate, not a hiring prediction."}
