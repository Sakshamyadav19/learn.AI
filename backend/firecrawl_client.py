"""
Firecrawl client for web scraping and search.
Scrapes URLs and searches the web for relevant content.
"""

import os
import logging
from typing import Optional, List
import httpx

logger = logging.getLogger(__name__)

FIRECRAWL_API_URL = os.getenv("FIRECRAWL_API_URL", "https://api.firecrawl.dev")


class FirecrawlClient:
    """
    Client for Firecrawl web scraping and search API.
    """

    def __init__(self):
        self.api_key = os.getenv("FIRECRAWL_API_KEY")
        if not self.api_key:
            logger.warning("FIRECRAWL_API_KEY not set. Web scraping will be disabled.")

    @property
    def is_available(self) -> bool:
        return self.api_key is not None

    async def scrape_url(self, url: str) -> str:
        """
        Scrape a URL and return clean markdown/text content.
        
        Args:
            url: URL to scrape
        
        Returns:
            Cleaned text content from the URL
        """
        if not self.api_key:
            logger.warning("Firecrawl API key not configured")
            return ""

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                }

                response = await client.post(
                    f"{FIRECRAWL_API_URL}/v1/scrape",
                    json={
                        "url": url,
                        "formats": ["markdown"],
                    },
                    headers=headers,
                )

                if response.status_code != 200:
                    logger.error(f"Firecrawl scrape error: {response.status_code} - {response.text}")
                    return ""

                data = response.json()
                
                # Extract content from response
                if data.get("success"):
                    result_data = data.get("data", {})
                    # Prefer markdown, fall back to other formats
                    if "markdown" in result_data:
                        return result_data["markdown"]
                    elif "content" in result_data:
                        return result_data["content"]
                    elif "text" in result_data:
                        return result_data["text"]
                
                logger.warning(f"Firecrawl scrape returned no content for {url}")
                return ""

        except Exception as e:
            logger.error(f"Firecrawl scrape failed for {url}: {e}", exc_info=True)
            return ""

    async def scrape_for_user_background(self, url: str) -> str:
        """
        Scrape a portfolio URL and extract a summary using Firecrawl v2 JSON extraction.
        Uses LLM to summarize page content for user profile background.

        Args:
            url: Portfolio URL to scrape

        Returns:
            User background string (AI-extracted summary from page content)
        """
        if not self.api_key:
            logger.warning("Firecrawl API key not configured")
            return ""

        try:
            async with httpx.AsyncClient(timeout=90.0) as client:
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                }
                response = await client.post(
                    f"{FIRECRAWL_API_URL}/v2/scrape",
                    json={
                        "url": url,
                        "formats": [
                            {
                                "type": "json",
                                "prompt": "Summarize this page content.",
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "summary": {"type": "string"},
                                    },
                                    "required": ["summary"],
                                },
                            }
                        ],
                    },
                    headers=headers,
                )

                if response.status_code != 200:
                    logger.error(f"Firecrawl scrape error: {response.status_code} - {response.text}")
                    return ""

                data = response.json()
                if not data.get("success"):
                    return ""

                print(data)

                result_data = data.get("data", {}) or {}
                extracted = result_data.get("json", {}) or {}
                summary = extracted.get("summary", "")

                if summary and isinstance(summary, str) and summary.strip():
                    return summary.strip()

                return ""
        except Exception as e:
            logger.error(f"Firecrawl scrape_for_user_background failed for {url}: {e}", exc_info=True)
            return ""

    async def search(self, query: str, limit: int = 5) -> List[dict]:
        """
        Search the web for a query and return URLs with metadata.
        
        Args:
            query: Search query
            limit: Maximum number of results
        
        Returns:
            List of search results with url, title, description
        """
        if not self.api_key:
            logger.warning("Firecrawl API key not configured")
            return []

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                }

                response = await client.post(
                    f"{FIRECRAWL_API_URL}/v1/search",
                    json={
                        "query": query,
                        "limit": limit,
                    },
                    headers=headers,
                )

                if response.status_code != 200:
                    logger.error(f"Firecrawl search error: {response.status_code} - {response.text}")
                    return []

                data = response.json()
                
                if data.get("success"):
                    return data.get("data", [])
                
                return []

        except Exception as e:
            logger.error(f"Firecrawl search failed for '{query}': {e}", exc_info=True)
            return []

    async def search_and_crawl(self, query: str, max_urls: int = 3) -> str:
        """
        Search for a topic and crawl the top results to get relevant content.
        
        Args:
            query: Topic to search for
            max_urls: Maximum number of URLs to crawl
        
        Returns:
            Combined text content from the top search results
        """
        if not self.api_key:
            logger.warning("Firecrawl API key not configured")
            return ""

        try:
            # First, search for the query
            search_results = await self.search(query, limit=max_urls)
            
            if not search_results:
                logger.info(f"No search results found for '{query}'")
                return ""

            # Extract URLs from search results
            urls = []
            for result in search_results[:max_urls]:
                url = result.get("url")
                if url:
                    urls.append(url)

            if not urls:
                return ""

            # Scrape each URL and combine content
            contents = []
            for url in urls:
                try:
                    content = await self.scrape_url(url)
                    if content:
                        # Truncate if very long
                        if len(content) > 5000:
                            content = content[:5000] + "..."
                        contents.append(f"Source: {url}\n\n{content}")
                except Exception as e:
                    logger.warning(f"Failed to scrape {url}: {e}")
                    continue

            if not contents:
                return ""

            return "\n\n---\n\n".join(contents)

        except Exception as e:
            logger.error(f"Firecrawl search_and_crawl failed for '{query}': {e}", exc_info=True)
            return ""


# Singleton instance
_firecrawl_client: Optional[FirecrawlClient] = None


def get_firecrawl_client() -> FirecrawlClient:
    """Get the singleton Firecrawl client instance."""
    global _firecrawl_client
    if _firecrawl_client is None:
        _firecrawl_client = FirecrawlClient()
    return _firecrawl_client
