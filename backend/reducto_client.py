"""
Reducto client for parsing documents and images.
Uses the official reductoai SDK: upload -> pipeline.run.
Extracts text from PDFs, images, and other document formats.
Supports batch processing with asyncio.gather.
"""

import asyncio
import json
import os
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple

import httpx

logger = logging.getLogger(__name__)

# Pipeline ID from Reducto Studio (set REDUCTO_PIPELINE_ID in .env to override)
DEFAULT_PIPELINE_ID = "k977f1c2ar13f873crp0rqs5t9809g4w"

# Batch processing configuration
MAX_BATCH_CONCURRENCY = 5

try:
    from reducto import AsyncReducto
    HAS_REDUCTO = True
except ImportError:
    HAS_REDUCTO = False
    AsyncReducto = None  # type: ignore


def _get_content_type(filename: str, mime_type: Optional[str] = None) -> str:
    """Determine content type from filename or mime_type."""
    if mime_type:
        return mime_type
    ext = filename.lower().split(".")[-1] if "." in filename else ""
    return {
        "pdf": "application/pdf",
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "gif": "image/gif",
        "webp": "image/webp",
        "doc": "application/msword",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "xls": "application/vnd.ms-excel",
        "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    }.get(ext, "application/octet-stream")


class ReductoClient:
    """
    Client for Reducto document parsing using the official SDK.
    Upload -> pipeline.run (pre-configured in Reducto Studio).
    """

    def __init__(self):
        self.api_key = os.getenv("REDUCTO_API_KEY")
        self.pipeline_id = os.getenv("REDUCTO_PIPELINE_ID", DEFAULT_PIPELINE_ID)
        self._client: Optional[AsyncReducto] = None
        if not self.api_key:
            logger.warning("REDUCTO_API_KEY not set. Document parsing will be disabled.")
        elif HAS_REDUCTO:
            self._client = AsyncReducto(api_key=self.api_key)

    @property
    def is_available(self) -> bool:
        return self.api_key is not None and self._client is not None

    async def parse_document(
        self,
        file_bytes: bytes,
        filename: str,
        mime_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Parse a document file and extract structured content.
        1. Upload file to Reducto
        2. Run pipeline (configured in Reducto Studio)
        3. Extract topic, data, urls from result.result.extract.result

        Args:
            file_bytes: Raw file bytes
            filename: Original filename (used for extension detection)
            mime_type: Optional MIME type

        Returns:
            Dict with {topic, data, urls} or empty dict on error
        """
        if not self.is_available:
            logger.warning("Reducto API key not configured or SDK not installed")
            return {}

        try:
            # Upload: use (filename, bytes, content_type) for bytes
            content_type = _get_content_type(filename, mime_type)
            file_input = (filename, file_bytes, content_type)
            upload = await self._client.upload(file=file_input)

            # Run pipeline (parse/extract configured in Studio)
            result = await self._client.pipeline.run(
                input=upload.file_id,
                pipeline_id=self.pipeline_id,
            )
            
            # Extract structured result
            return self._extract_pipeline_result(result, filename)

        except Exception as e:
            logger.error(f"Reducto parsing failed: {e}", exc_info=True)
            return {}

    def _extract_pipeline_result(self, result, filename: str = "") -> Dict[str, Any]:
        """
        Extract topic, data, urls from pipeline result.
        Handles result.result.extract.result structure.
        """
        if result is None or not hasattr(result, "result") or result.result is None:
            return {}

        res = result.result
        
        # Try extract step first: result.result.extract.result
        if hasattr(res, "extract") and res.extract is not None:
            ext = res.extract
            inner = getattr(ext, "result", None)
            if inner is not None:
                # Get raw fields (Reducto returns topic/data as {value: str, citations: [...]})
                def _get_field(obj, key, default):
                    if isinstance(obj, dict):
                        return obj.get(key, default)
                    return getattr(obj, key, None) or default

                def _unwrap_value(x, default):
                    """Extract .value when present (Reducto format: {value: str, citations: [...]})."""
                    if x is None:
                        return default
                    if isinstance(x, dict) and "value" in x:
                        return x["value"]
                    return x if (x is not None and x != "") else default

                topic_raw = _get_field(inner, "topic", filename)
                data_raw = _get_field(inner, "data", "")
                urls_raw = _get_field(inner, "urls", [])

                topic = _unwrap_value(topic_raw, filename)
                data = _unwrap_value(data_raw, "")
                urls = urls_raw if isinstance(urls_raw, list) else (list(urls_raw) if urls_raw else [])

                if not isinstance(topic, str):
                    topic = str(topic) if topic else filename
                if not isinstance(data, str):
                    data = str(data) if data else ""

                return {"topic": topic, "data": data, "urls": urls}
        
        # Fallback: try parse step
        if hasattr(res, "parse") and res.parse is not None:
            parse_res = res.parse
            inner = getattr(parse_res, "result", None)
            if inner is not None:
                chunks = getattr(inner, "chunks", []) or []
                text = self._extract_text_from_chunks(chunks)
                return {"topic": filename, "data": text, "urls": []}
        
        return {}

    async def process_documents_batch(
        self,
        files: List[Tuple[bytes, str, Optional[str]]],
    ) -> List[Dict[str, Any]]:
        """
        Process multiple documents in parallel with batch concurrency control.
        
        Args:
            files: List of (file_bytes, filename, mime_type) tuples
            
        Returns:
            List of {topic, data, urls} dicts for each file
        """
        if not self.is_available:
            logger.warning("Reducto not available for batch processing")
            return []
        
        if not files:
            return []
        
        # Limit to MAX_BATCH_CONCURRENCY
        sem = asyncio.Semaphore(MAX_BATCH_CONCURRENCY)
        
        async def process_single(file_tuple: Tuple[bytes, str, Optional[str]]) -> Dict[str, Any]:
            file_bytes, filename, mime_type = file_tuple
            async with sem:
                try:
                    result = await self.parse_document(file_bytes, filename, mime_type)
                    return result
                except Exception as e:
                    logger.error(f"Batch item failed for {filename}: {e}")
                    return {}
        
        # Process all files concurrently
        tasks = [process_single(f) for f in files]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions and empty results
        final_results = []
        for i, r in enumerate(results):
            if isinstance(r, Exception):
                logger.error(f"Batch item {i} raised exception: {r}")
                final_results.append({})
            elif isinstance(r, dict):
                final_results.append(r)
            else:
                final_results.append({})
        
        logger.info(f"Batch processed {len(files)} files, {sum(1 for r in final_results if r)} successful")
        return final_results

    def _extract_text_from_pipeline_result(self, result) -> str:
        """
        Extract text from pipeline response.
        Handles result.result.parse (chunks) or result.result.extract.
        """
        if result is None or not hasattr(result, "result") or result.result is None:
            return ""

        res = result.result

        # Parse step: result.result.parse.result.chunks
        if hasattr(res, "parse") and res.parse is not None:
            parse_res = res.parse
            inner = getattr(parse_res, "result", None)
            if inner is not None:
                # Handle URL result (large docs return URL instead of inline)
                if getattr(inner, "type", None) == "url":
                    return ""  # URL fetch would require async; pipeline usually returns inline
                chunks = getattr(inner, "chunks", []) or []
                return self._extract_text_from_chunks(chunks)

        # Extract step: single structured output (convert to string)
        if hasattr(res, "extract") and res.extract is not None:
            ext = res.extract
            inner = getattr(ext, "result", None)
            if inner is not None:
                return str(inner) if not isinstance(inner, str) else inner

        return ""

    def _extract_text_from_chunks(self, chunks: List) -> str:
        """
        Extract text from parse result chunks.
        Each chunk has: content (full Markdown), embed (embedding-optimized).
        Uses embed when available (better for RAG/LLM), else content.
        """
        if not chunks:
            return ""

        parts = []
        for chunk in chunks:
            # Prefer embed for RAG/LLM use (more compact), fallback to content
            text = None
            if hasattr(chunk, "embed") and chunk.embed:
                text = chunk.embed
            elif hasattr(chunk, "content") and chunk.content:
                text = chunk.content
            elif isinstance(chunk, dict):
                text = chunk.get("embed") or chunk.get("content")
            if text and isinstance(text, str) and text.strip():
                parts.append(text.strip())

        result = "\n\n".join(parts) if parts else ""
        if result:
            preview = result[:100].replace("\n", " ")
            logger.info(f"Reducto embed/content (first 100 chars): {preview!r}")
        return result

    async def parse_document_url(self, url: str) -> str:
        """
        Parse a document from a URL (no upload needed).
        Pass URL directly to pipeline.run.
        """
        if not self.is_available:
            logger.warning("Reducto API key not configured")
            return ""

        try:
            result = await self._client.pipeline.run(
                input=url,
                pipeline_id=self.pipeline_id,
            )
            return self._extract_text_from_pipeline_result(result)

        except Exception as e:
            logger.error(f"Reducto URL parsing failed: {e}", exc_info=True)
            return ""


# Singleton instance
_reducto_client: Optional[ReductoClient] = None


def get_reducto_client() -> ReductoClient:
    """Get the singleton Reducto client instance."""
    global _reducto_client
    if _reducto_client is None:
        _reducto_client = ReductoClient()
    return _reducto_client
