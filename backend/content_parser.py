"""
Content Parser — Deterministic cleaning of saved post content.

Strips metadata, URLs, social media artifacts, and formatting noise
so that only the substantive textual content reaches the LLM agents.
"""

import re
from typing import List, Dict, Any


def clean_post_content(raw_content: str) -> str:
    """
    Clean a single post's raw text content.
    - Remove URLs
    - Remove hashtag symbols but keep the words (#AI -> AI)
    - Remove @mention symbols but keep the name (@user -> user)
    - Remove common social media artifacts
    - Collapse excessive whitespace
    """
    text = raw_content

    # Remove URLs
    text = re.sub(r"https?://\S+", "", text)

    # Remove hashtag symbols but keep words
    text = re.sub(r"#(\w+)", r"\1", text)

    # Remove @ symbol from mentions but keep the name
    text = re.sub(r"@(\w+)", r"\1", text)

    # Remove common social media artifacts
    artifacts = [
        r"\bShow more\b",
        r"\bSee translation\b",
        r"\bPromoted\b",
        r"\bSponsored\b",
        r"\bReply\b",
        r"\bRetweet\b",
        r"\b\d+\s*(likes?|retweets?|replies|comments?|shares?|views?)\b",
    ]
    for pattern in artifacts:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE)

    # Collapse multiple blank lines into one
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Strip each line and drop empty lines
    lines = [line.strip() for line in text.split("\n")]
    lines = [line for line in lines if line]

    return "\n".join(lines)


def parse_saved_posts(posts: List[Dict[str, Any]]) -> str:
    """
    Take a list of saved-post dicts (from DB rows), extract only the
    ``content`` field, clean each one, and return a single combined string
    with ``---`` separators.  No metadata (author, platform, dates) is
    included in the output.
    """
    cleaned_sections: list[str] = []

    for post in posts:
        raw_content = post.get("content", "")
        if not raw_content.strip():
            continue

        cleaned = clean_post_content(raw_content)
        if cleaned:
            cleaned_sections.append(cleaned)

    return "\n\n---\n\n".join(cleaned_sections)
