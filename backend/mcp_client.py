"""
MCP (Model Context Protocol) client for calling Notion and Drive MCP servers.
Each MCP server accepts user_id and topic, and uses stored OAuth tokens to fetch content.
"""

import os
import logging
from typing import Optional
import httpx

logger = logging.getLogger(__name__)


class MCPClient:
    """
    Client for calling custom Notion and Drive MCP servers.
    
    The MCP servers are expected to:
    1. Accept user_id and topic as parameters
    2. Load the user's OAuth token from MongoDB
    3. Call Notion/Drive APIs to search and fetch relevant content
    4. Return the content as text
    """

    def __init__(self):
        self.notion_mcp_url = os.getenv("NOTION_MCP_URL")
        self.drive_mcp_url = os.getenv("GDRIVE_MCP_URL")

        if not self.notion_mcp_url:
            logger.warning("NOTION_MCP_URL not set. Notion integration will be disabled.")
        if not self.drive_mcp_url:
            logger.warning("GDRIVE_MCP_URL not set. Google Drive integration will be disabled.")

    @property
    def notion_available(self) -> bool:
        return self.notion_mcp_url is not None

    @property
    def drive_available(self) -> bool:
        return self.drive_mcp_url is not None

    async def get_notion_content_for_topic(
        self,
        user_id: str,
        topic: str,
    ) -> str:
        """
        Call the Notion MCP server to get relevant pages for a topic.
        
        Args:
            user_id: User's ID (the MCP server will look up their Notion token)
            topic: Topic to search for in Notion
        
        Returns:
            Combined text content from relevant Notion pages
        """
        if not self.notion_mcp_url:
            logger.warning("Notion MCP URL not configured")
            return ""

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                # Call the MCP server's tool
                response = await client.post(
                    f"{self.notion_mcp_url}/tools/get_relevant_pages",
                    json={
                        "user_id": user_id,
                        "topic": topic,
                    },
                )

                if response.status_code != 200:
                    logger.error(f"Notion MCP error: {response.status_code} - {response.text}")
                    return ""

                data = response.json()
                
                # Extract content from response
                if "content" in data:
                    return data["content"]
                elif "text" in data:
                    return data["text"]
                elif "result" in data:
                    return data["result"]

                logger.warning(f"Unexpected Notion MCP response format: {list(data.keys())}")
                return ""

        except Exception as e:
            logger.error(f"Notion MCP call failed: {e}", exc_info=True)
            return ""

    async def get_drive_content_for_topic(
        self,
        user_id: str,
        topic: str,
    ) -> str:
        """
        Call the Google Drive MCP server to get relevant files for a topic.
        
        Args:
            user_id: User's ID (the MCP server will look up their Drive token)
            topic: Topic to search for in Drive
        
        Returns:
            Combined text content from relevant Drive files
        """
        if not self.drive_mcp_url:
            logger.warning("Drive MCP URL not configured")
            return ""

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                # Call the MCP server's tool
                response = await client.post(
                    f"{self.drive_mcp_url}/tools/get_relevant_files",
                    json={
                        "user_id": user_id,
                        "topic": topic,
                    },
                )

                if response.status_code != 200:
                    logger.error(f"Drive MCP error: {response.status_code} - {response.text}")
                    return ""

                data = response.json()
                
                # Extract content from response
                if "content" in data:
                    return data["content"]
                elif "text" in data:
                    return data["text"]
                elif "result" in data:
                    return data["result"]

                logger.warning(f"Unexpected Drive MCP response format: {list(data.keys())}")
                return ""

        except Exception as e:
            logger.error(f"Drive MCP call failed: {e}", exc_info=True)
            return ""


# Singleton instance
_mcp_client: Optional[MCPClient] = None


def get_mcp_client() -> MCPClient:
    """Get the singleton MCP client instance."""
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = MCPClient()
    return _mcp_client
