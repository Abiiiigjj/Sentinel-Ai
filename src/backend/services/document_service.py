"""
Document Service - Document Processing Pipeline
Handles document upload, parsing, chunking, PII detection, and vector storage
"""
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
from io import BytesIO
import uuid

logger = logging.getLogger(__name__)

# Try to import document processing libraries
try:
    from pypdf import PdfReader
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    logger.warning("pypdf not available. PDF processing disabled.")

try:
    from docx import Document as DocxDocument
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    logger.warning("python-docx not available. DOCX processing disabled.")


_PII_LABELS: dict[str, str] = {
    "PER": "Person(en)",
    "LOC": "Ort(e)",
    "ORG": "Organisation(en)",
    "iban": "IBAN(s)",
    "email": "E-Mail-Adresse(n)",
    "phone_de": "Telefonnummer(n)",
    "date_de": "Datum/Daten",
    "plz_de": "Postleitzahl(en)",
    "tax_id": "Steuer-ID(s)",
    "account_de": "Kontonummer(n)",
}


def _format_pii_summary(distribution: dict) -> str:
    """Convert raw PII type distribution to human-readable German summary."""
    parts = []
    for key, count in sorted(distribution.items(), key=lambda x: -x[1]):
        label = _PII_LABELS.get(key, key)
        parts.append(f"{count} {label}")
    return "Gefunden: " + ", ".join(parts) if parts else "Keine PII"


class DocumentService:
    """Service for document processing and management."""

    def __init__(
        self,
        vector_store,
        pii_service,
        llm_service,
        audit_service,
        ocr_service=None,
        database_service=None,
        documents_dir: str | Path = "./data/documents",
        chunk_size: int = 500,
        chunk_overlap: int = 50
    ):
        self.vector_store = vector_store
        self.pii_service = pii_service
        self.llm_service = llm_service
        self.audit_service = audit_service
        self.ocr_service = ocr_service
        self.database_service = database_service

        self.documents_dir = Path(documents_dir)
        self.documents_dir.mkdir(parents=True, exist_ok=True)

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        logger.info("Document service initialized.")
    
    async def process_document(
        self,
        filename: str,
        content: bytes,
        file_type: str,
        user_id: str = "system"
    ) -> dict:
        """
        Process an uploaded document through the full pipeline.
        
        Args:
            filename: Original filename
            content: File content as bytes
            file_type: File extension (e.g., '.pdf')
            user_id: ID of uploading user
            
        Returns:
            Processing result with document ID and stats
        """
        document_id = str(uuid.uuid4())
        
        logger.info(f"Processing document: {filename} (ID: {document_id})")
        
        # Track OCR usage
        ocr_used = False
        ocr_confidence = None
        
        # 1. Extract text from document (with OCR fallback)
        text, ocr_result = await self._extract_text(content, file_type)
        if ocr_result and ocr_result.ocr_used:
            ocr_used = True
            ocr_confidence = ocr_result.confidence
        
        if not text:
            raise ValueError(f"Could not extract text from {filename}")
        
        logger.info(f"Extracted {len(text)} characters from {filename} (OCR: {ocr_used})")
        
        # 2. Split into chunks
        chunks = self._chunk_text(text)
        logger.info(f"Created {len(chunks)} chunks")
        
        # 3. PII detection and masking
        pii_detected = False
        pii_summary = None
        masked_chunks = []
        
        for chunk in chunks:
            pii_result = self.pii_service.detect_pii(chunk, mask=True)
            masked_chunks.append(pii_result.masked_text)
            if pii_result.pii_detected:
                pii_detected = True
        
        if pii_detected:
            pii_results = self.pii_service.detect_in_chunks(chunks)
            pii_stats = self.pii_service.get_pii_stats(pii_results)
            pii_summary = _format_pii_summary(pii_stats.get("type_distribution", {}))
            logger.info(f"PII detected in {filename}: {pii_summary}")
        
        # 4. Generate embeddings for masked chunks
        embeddings = await self.llm_service.generate_embeddings_batch(masked_chunks)
        
        # 5. Store in vector database
        chunk_ids = [f"{document_id}_chunk_{i}" for i in range(len(masked_chunks))]
        metadatas = [
            {
                "document_id": document_id,
                "filename": filename,
                "chunk_index": i,
                "total_chunks": len(masked_chunks),
                "pii_masked": pii_detected,
                "ocr_used": ocr_used,
                "uploaded_at": datetime.utcnow().isoformat()
            }
            for i in range(len(masked_chunks))
        ]
        
        await self.vector_store.add_documents(
            documents=masked_chunks,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=chunk_ids
        )
        
        # 6. Save to SQLite (single source of truth)
        if self.database_service:
            self.database_service.add_document(
                doc_id=document_id,
                filename=filename,
                file_size=len(content),
                file_type=file_type,
                chunk_count=len(chunks),
                pii_detected=pii_detected,
                pii_summary=pii_summary or ""
            )
        
        # 7. Audit log
        await self.audit_service.log(
            user_id=user_id,
            action="document_processed",
            details=f"Document '{filename}' processed: {len(chunks)} chunks, PII: {pii_detected}, OCR: {ocr_used}",
            metadata={
                "document_id": document_id,
                "chunks": len(chunks),
                "pii_detected": pii_detected,
                "ocr_used": ocr_used,
                "ocr_confidence": ocr_confidence
            }
        )
        
        return {
            "id": document_id,
            "filename": filename,
            "chunk_count": len(chunks),
            "pii_detected": pii_detected,
            "pii_summary": pii_summary,
            "ocr_used": ocr_used,
            "ocr_confidence": ocr_confidence
        }
    
    async def _extract_text(self, content: bytes, file_type: str) -> tuple[Optional[str], Optional[object]]:
        """
        Extract text from document based on file type.
        
        Returns:
            Tuple of (extracted_text, ocr_result_or_None)
        """
        file_type = file_type.lower()
        
        if file_type == ".pdf":
            return self._extract_pdf(content)
        elif file_type in [".docx", ".doc"]:
            return self._extract_docx(content), None
        elif file_type in [".txt", ".md"]:
            return content.decode("utf-8", errors="ignore"), None
        elif file_type in [".png", ".jpg", ".jpeg", ".tiff", ".tif"]:
            return self._extract_image(content)
        else:
            logger.warning(f"Unsupported file type: {file_type}")
            return None, None
    
    def _extract_image(self, content: bytes) -> tuple[Optional[str], Optional[object]]:
        """Extract text from an image file using OCR."""
        if not self.ocr_service:
            logger.error("OCR service not available for image processing")
            return None, None
        
        ocr_result = self.ocr_service.ocr_image(content)
        if ocr_result.text:
            return ocr_result.text, ocr_result
        return None, ocr_result
    
    def _extract_pdf(self, content: bytes) -> tuple[Optional[str], Optional[object]]:
        """Extract text from PDF, with automatic OCR fallback for scanned documents."""
        if not PDF_AVAILABLE:
            logger.error("PDF extraction not available")
            return None, None
        
        try:
            reader = PdfReader(BytesIO(content))
            text_parts = []
            
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
            
            extracted_text = "\n\n".join(text_parts)
            
            # Check if PDF is scanned (little/no extractable text)
            if self.ocr_service and self.ocr_service.is_scanned_pdf(
                extracted_text, len(reader.pages)
            ):
                logger.info("📸 PDF hat wenig Text → OCR-Fallback wird gestartet...")
                ocr_result = self.ocr_service.ocr_pdf(content)
                if ocr_result.text:
                    return ocr_result.text, ocr_result
                # OCR failed, return whatever pypdf got
                logger.warning("OCR lieferte keinen Text, nutze pypdf-Ergebnis")
            
            return extracted_text, None
            
        except Exception as e:
            error_msg = str(e)
            if "invalid pdf header" in error_msg.lower() or "eof marker" in error_msg.lower():
                logger.error(f"PDF file is corrupted or invalid: {e}")
                raise ValueError(f"PDF-Datei ist beschädigt oder ungültig. Bitte verwenden Sie eine gültige PDF-Datei.")
            else:
                logger.error(f"PDF extraction error: {e}")
                raise ValueError(f"PDF-Extraktion fehlgeschlagen: {error_msg}")
    
    def _extract_docx(self, content: bytes) -> Optional[str]:
        """Extract text from DOCX."""
        if not DOCX_AVAILABLE:
            logger.error("DOCX extraction not available")
            return None
        
        try:
            doc = DocxDocument(BytesIO(content))
            text_parts = []
            
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)
            
            return "\n\n".join(text_parts)
        except Exception as e:
            logger.error(f"DOCX extraction error: {e}")
            return None
    
    def _chunk_text(self, text: str) -> list[str]:
        """
        Split text into overlapping chunks.
        Uses sentence-aware splitting for better semantic coherence.
        """
        # Normalize whitespace
        text = " ".join(text.split())
        
        # Simple sentence-aware chunking
        sentences = text.replace(". ", ".\n").replace("? ", "?\n").replace("! ", "!\n").split("\n")
        
        chunks = []
        current_chunk = []
        current_length = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            sentence_length = len(sentence)
            
            if current_length + sentence_length > self.chunk_size and current_chunk:
                # Save current chunk
                chunks.append(" ".join(current_chunk))
                
                # Start new chunk with overlap
                overlap_text = " ".join(current_chunk)
                if len(overlap_text) > self.chunk_overlap:
                    # Keep last part for overlap
                    words = overlap_text.split()
                    overlap_words = []
                    overlap_len = 0
                    for word in reversed(words):
                        if overlap_len + len(word) < self.chunk_overlap:
                            overlap_words.insert(0, word)
                            overlap_len += len(word) + 1
                        else:
                            break
                    current_chunk = overlap_words
                    current_length = overlap_len
                else:
                    current_chunk = []
                    current_length = 0
            
            current_chunk.append(sentence)
            current_length += sentence_length + 1
        
        # Don't forget the last chunk
        if current_chunk:
            chunks.append(" ".join(current_chunk))
        
        return chunks
    
    async def list_documents(self) -> list[dict]:
        """List all processed documents from SQLite."""
        if not self.database_service:
            return []
        rows = self.database_service.get_all_documents(limit=500)
        return [
            {
                "id": row["id"],
                "filename": row["filename"],
                "uploaded_at": datetime.fromisoformat(row["uploaded_at"]),
                "chunk_count": row.get("chunk_count", 0),
                "pii_detected": bool(row.get("pii_detected", False)),
                "pii_summary": row.get("pii_summary"),
                "ocr_used": False,
                "ocr_confidence": None,
            }
            for row in rows
        ]

    async def get_document(self, document_id: str) -> Optional[dict]:
        """Get document metadata by ID from SQLite."""
        if not self.database_service:
            return None
        return self.database_service.get_document(document_id)
    
    async def delete_document(self, document_id: str) -> bool:
        """
        DSGVO-compliant complete deletion of a document (Art. 17 DSGVO).
        Removes data from: VectorStore (ChromaDB) + SQLite DB.
        """
        if not self.database_service:
            return False

        if self.database_service.get_document(document_id) is None:
            return False

        # 1. Delete from vector store (embeddings + chunks)
        await self.vector_store.delete_by_document_id(document_id)

        # 2. Delete from SQLite (logs deletion in audit_log)
        self.database_service.delete_document_complete(document_id)

        logger.info(f"DSGVO deletion complete for document: {document_id}")
        return True
    
    async def get_stats(self) -> dict:
        """Get document statistics from SQLite."""
        if not self.database_service:
            return {"total_documents": 0, "total_chunks": 0, "pii_documents": 0}
        stats = self.database_service.get_statistics()
        rows = self.database_service.get_all_documents(limit=10000)
        total_chunks = sum(r.get("chunk_count", 0) for r in rows)
        return {
            "total_documents": stats.get("total_documents", 0),
            "total_chunks": total_chunks,
            "pii_documents": stats.get("pii_documents", 0),
        }
    
    async def search_documents(self, query: str, k: int = 5) -> list[dict]:
        """Search across all documents."""
        return await self.vector_store.search(query, k=k)
