import time
from typing import List
from duckduckgo_search import DDGS
from models import SearchResult, SourceType


_NEWS_DOMAINS = {"bbc", "cnn", "reuters", "apnews", "nytimes", "theguardian",
                  "bloomberg", "techcrunch", "wired", "verge"}
_RATE_LIMIT_DELAY = 1.2  # seconds between calls


def _classify_source(url: str) -> SourceType:
    url_lower = url.lower()
    if ".edu" in url_lower or ".ac." in url_lower:
        return SourceType.ACADEMIC
    if ".gov" in url_lower:
        return SourceType.OFFICIAL
    if any(d in url_lower for d in _NEWS_DOMAINS):
        return SourceType.NEWS
    return SourceType.BLOG


def search(query: str, num_results: int = 5) -> List[SearchResult]:
    """Search DuckDuckGo and return structured results."""
    try:
        time.sleep(_RATE_LIMIT_DELAY)
        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=num_results):
                results.append(SearchResult(
                    url=r.get("href", ""),
                    title=r.get("title", ""),
                    snippet=r.get("body", ""),
                    source_type=_classify_source(r.get("href", ""))
                ))
        return results
    except Exception as e:
        print(f"[web_search] Search failed for '{query}': {e}")
        return []
