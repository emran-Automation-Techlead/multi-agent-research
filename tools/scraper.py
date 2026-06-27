import asyncio
from typing import List, Optional
import aiohttp
import trafilatura
from models import ScrapedContent

_TIMEOUT = aiohttp.ClientTimeout(total=10)
_HEADERS = {"User-Agent": "AgentFlowResearch/1.0 (educational research bot)"}


def _compute_credibility(url: str, content: str, title: str) -> float:
    score = 0.5
    if len(content) > 500:
        score += 0.2
    if ".edu" in url or ".gov" in url:
        score += 0.2
    if title:
        score += 0.1
    return min(score, 1.0)


async def fetch_content(url: str) -> Optional[ScrapedContent]:
    """Fetch and extract main text content from a URL."""
    try:
        async with aiohttp.ClientSession(headers=_HEADERS, timeout=_TIMEOUT) as session:
            async with session.get(url, ssl=False) as response:
                if response.status != 200:
                    return None
                html = await response.text(errors="replace")

        content = trafilatura.extract(
            html,
            include_comments=False,
            include_tables=True,
            no_fallback=False
        )
        if not content or len(content.strip()) < 50:
            return None

        title = trafilatura.extract_metadata(html)
        title_str = title.title if title and title.title else url.split("/")[-1]
        content_trimmed = content.strip()

        return ScrapedContent(
            url=url,
            title=title_str,
            content=content_trimmed,
            word_count=len(content_trimmed.split()),
            credibility_score=_compute_credibility(url, content_trimmed, title_str)
        )
    except Exception as e:
        print(f"[scraper] Failed to fetch {url}: {e}")
        return None


async def fetch_multiple(urls: List[str]) -> List[ScrapedContent]:
    """Fetch multiple URLs concurrently."""
    tasks = [fetch_content(url) for url in urls]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return [r for r in results if isinstance(r, ScrapedContent)]
