import re
import requests
import xml.etree.ElementTree as ET

# --------------------------------
# API CONFIGURATION
# --------------------------------

GDELT_API = "https://api.gdeltproject.org/api/v2/doc/doc"

GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

TIMEOUT = 20


def clean_search_query(query, max_words=8):
    """Remove punctuation and keep core keywords for better search recall."""
    cleaned = re.sub(r"[^\w\s]", " ", query)
    words = [w for w in cleaned.split() if len(w) > 1]
    return " ".join(words[:max_words])


# --------------------------------
# 1. SEARCH NEWS USING GDELT
# --------------------------------

def search_gdelt(query, max_results=5):

    short_query = clean_search_query(query, max_words=7)
    formatted_query = f"({short_query})" if " " in short_query else short_query

    params = {
        "query": formatted_query,
        "mode": "ArtList",
        "format": "json",
        "maxrecords": max_results,
        "sort": "HybridRel"
    }

    response = requests.get(
        GDELT_API,
        params=params,
        headers=HEADERS,
        timeout=TIMEOUT
    )

    response.raise_for_status()
    data = response.json()

    articles = []

    for item in data.get("articles", []):
        articles.append({
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "date": item.get("seendate", ""),
            "source": item.get("domain", ""),
            "source_url": item.get("domain", ""),
            "provider": "GDELT"
        })

    return articles


# --------------------------------
# 2. SEARCH NEWS USING GOOGLE RSS
# --------------------------------

def search_google_news(query, max_results=5):

    short_query = clean_search_query(query, max_words=9)

    params = {
        "q": short_query,
        "hl": "en-IN",
        "gl": "IN",
        "ceid": "IN:en"
    }

    response = requests.get(
        GOOGLE_NEWS_RSS,
        params=params,
        headers=HEADERS,
        timeout=TIMEOUT
    )

    response.raise_for_status()
    root = ET.fromstring(response.content)

    articles = []

    for item in root.findall(".//item")[:max_results]:

        source_element = item.find("source")

        source_name = ""
        source_url = ""

        if source_element is not None:
            source_name = source_element.text or ""
            source_url = source_element.get("url", "")

        articles.append({
            "title": item.findtext("title", ""),
            "url": item.findtext("link", ""),
            "date": item.findtext("pubDate", ""),
            "source": source_name,
            "source_url": source_url,
            "provider": "Google News RSS"
        })

    return articles


# --------------------------------
# 3. MAIN NEWS SEARCH FUNCTION
# --------------------------------

def search_related_news(query, max_results=5):

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Please provide a valid news headline.")

    query = query.strip()

    # 1. Try GDELT
    try:
        articles = search_gdelt(query, max_results)
        if articles:
            return {
                "status": "success",
                "provider": "GDELT",
                "query": query,
                "articles": articles
            }
    except Exception as error:
        print("GDELT Warning:", error)

    # 2. Try Google News RSS
    try:
        articles = search_google_news(query, max_results)
        if articles:
            return {
                "status": "success",
                "provider": "Google News RSS",
                "query": query,
                "articles": articles
            }

        return {
            "status": "no_results",
            "provider": "Google News RSS",
            "query": query,
            "articles": []
        }

    except Exception as error:
        print("Google News Error:", error)
        return {
            "status": "unavailable",
            "provider": None,
            "query": query,
            "articles": [],
            "message": "External news sources are currently unavailable."
        }