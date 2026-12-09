import re
from urllib.parse import urlparse
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime


STOP_WORDS = {
    "the", "is", "are", "was", "were", "a", "an",
    "and", "or", "of", "to", "in", "on", "for",
    "with", "by", "from", "at", "as", "this",
    "that", "it", "its", "has", "have", "had",
    "will", "be", "been", "after", "before",
    "today", "tonight", "aj", "ajker"
}

TODAY_WORDS = {"today", "tonight", "aj", "ajker"}

# Headlines that debunk a claim rather than report it
DEBUNK_PATTERNS = [
    r"fact[\s-]?check", r"\bhoax", r"\bfake\b", r"\bfalse(ly)?\b",
    r"\bmisleading\b", r"\bdebunk", r"\brumou?rs?\b", r"\bno truth\b",
    r"\bnot true\b", r"\bmisinformation\b", r"\bdisinformation\b",
    r"\bdoctored\b", r"\bmorphed\b", r"\bclarif(y|ies|ied)\b",
    r"\bdenies\b", r"\bdenied\b", r"\bis alive\b", r"\bviral (claim|message|video|post)\b",
]

RECENT_DAYS = 30

MONTHS = {
    "january": "jan", "jan": "jan", "february": "feb", "feb": "feb",
    "march": "mar", "mar": "mar", "april": "apr", "apr": "apr",
    "may": "may", "june": "jun", "jun": "jun", "july": "jul", "jul": "jul",
    "august": "aug", "aug": "aug", "september": "sep", "sept": "sep",
    "sep": "sep", "october": "oct", "oct": "oct", "november": "nov",
    "nov": "nov", "december": "dec", "dec": "dec",
}


def extract_details(text):
    """Specific checkable facts in a claim: numbers (1st -> 1, 5,000 -> 5000)
    and month names. Topic words alone can't confirm these."""
    if not isinstance(text, str):
        return set()
    lowered = text.lower().replace(",", "")
    details = set()
    for num in re.findall(r"\b(\d+(?:\.\d+)?)(?:st|nd|rd|th)?\b", lowered):
        details.add("n:" + num.lstrip("0") if num.strip("0") else "n:0")
    for word in re.findall(r"[a-z]+", lowered):
        if word in MONTHS:
            details.add("m:" + MONTHS[word])
    return details


def is_debunk_headline(text):
    if not isinstance(text, str):
        return False
    lowered = text.lower()
    return any(re.search(p, lowered) for p in DEBUNK_PATTERNS)


def is_today_claim(text):
    if not isinstance(text, str):
        return False
    words = set(re.findall(r"[a-zA-Z0-9]+", text.lower()))
    return bool(words.intersection(TODAY_WORDS))


def extract_keywords(text):
    if not isinstance(text, str):
        return set()

    words = re.findall(r"[a-zA-Z0-9]+", text.lower())

    return {
        word for word in words
        if len(word) > 2 and word not in STOP_WORDS
    }


def calculate_similarity(text1, text2):
    words1 = extract_keywords(text1)
    words2 = extract_keywords(text2)

    if not words1 or not words2:
        return 0.0

    common_words = words1.intersection(words2)
    total_words = words1.union(words2)

    similarity = len(common_words) / len(total_words)

    return round(similarity * 100, 2)


def get_source_domain(url):
    try:
        domain = urlparse(url).netloc.lower()

        if domain.startswith("www."):
            domain = domain[4:]

        return domain if domain else "Unknown"

    except Exception:
        return "Unknown"


def remove_duplicate_articles(articles):
    unique_articles = []
    seen = set()

    for article in articles:
        title = article.get("title", "").strip().lower()

        source_url = (
            article.get("source_url")
            or article.get("url", "")
        )

        domain = get_source_domain(source_url)
        key = (title, domain)

        if title and key not in seen:
            seen.add(key)
            unique_articles.append(article)

    return unique_articles


def parse_publication_date(date_text):
    if not date_text:
        return None

    try:
        date_value = datetime.fromisoformat(
            date_text.replace("Z", "+00:00")
        )

        if date_value.tzinfo is None:
            date_value = date_value.replace(tzinfo=timezone.utc)

        return date_value

    except (ValueError, TypeError):
        pass

    try:
        date_value = parsedate_to_datetime(date_text)

        if date_value.tzinfo is None:
            date_value = date_value.replace(tzinfo=timezone.utc)

        return date_value

    except (ValueError, TypeError, OverflowError):
        return None


def calculate_article_age(date_text):
    publication_date = parse_publication_date(date_text)

    if publication_date is None:
        return {
            "publication_date": date_text or "Unknown",
            "age_days": None,
            "date_status": "Unknown date"
        }

    current_date = datetime.now(timezone.utc)

    age_days = (
        current_date - publication_date.astimezone(timezone.utc)
    ).total_seconds() / 86400

    if age_days < 0:
        return {
            "publication_date": publication_date.isoformat(),
            "age_days": None,
            "date_status": "Future date - check date"
        }

    age_days = round(age_days, 1)

    if age_days <= 2:
        status = "Today / Very Recent"
    elif age_days <= 7:
        status = "Recent (Within 7 days)"
    elif age_days <= 30:
        status = "Within last 30 days"
    else:
        status = "Older article"

    return {
        "publication_date": publication_date.isoformat(),
        "age_days": age_days,
        "date_status": status
    }


def compare_evidence(original_title, original_text, related_articles):

    related_articles = remove_duplicate_articles(related_articles)

    today_claim = is_today_claim(original_title + " " + original_text)

    original_full_keywords = extract_keywords(
        original_title + " " + original_text
    )

    supporting = []
    unrelated = []
    outdated_matches = []
    debunking = []

    claim_details = extract_details(original_title + " " + original_text)

    for article in related_articles:

        article_title = article.get("title", "")

        similarity = calculate_similarity(
            original_title,
            article_title
        )

        article_keywords = extract_keywords(article_title)

        common_keywords = original_full_keywords.intersection(
            article_keywords
        )

        date_info = calculate_article_age(
            article.get("date", "")
        )

        source_url = (
            article.get("source_url")
            or article.get("url", "")
        )

        result = {
            "title": article_title,
            "source": article.get("source", ""),
            "source_domain": get_source_domain(source_url),
            "url": article.get("url", ""),
            "source_url": article.get("source_url", ""),
            "date": article.get("date", ""),
            "publication_date": date_info["publication_date"],
            "age_days": date_info["age_days"],
            "date_status": date_info["date_status"],
            "provider": article.get("provider", ""),
            "similarity": similarity,
            "matching_keywords": sorted(common_keywords)
        }

        is_keyword_match = similarity >= 15 or len(common_keywords) >= 3

        # Does this article confirm the claim's specific numbers/dates?
        article_details = extract_details(article_title)
        result["confirms_details"] = (
            not claim_details or claim_details.issubset(article_details)
        )

        # A fact-check / hoax headline about the same topic is evidence
        # AGAINST the claim, never support for it.
        result["is_debunk"] = is_debunk_headline(article_title)
        if result["is_debunk"] and (
            similarity >= 10 or len(common_keywords) >= 2
        ):
            debunking.append(result)
            continue

        if is_keyword_match:
            age_days = date_info["age_days"]

            # If user claims "today/aj", require article within last 2 days
            if today_claim and (age_days is None or age_days > 2):
                outdated_matches.append(result)
                unrelated.append(result)
            else:
                supporting.append(result)
        else:
            unrelated.append(result)

    supporting.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    debunking.sort(key=lambda item: item["similarity"], reverse=True)

    recent_supporting = [
        item for item in supporting
        if item["age_days"] is not None and item["age_days"] <= RECENT_DAYS
    ]

    detail_confirmed = [i for i in supporting if i["confirms_details"]]

    return {
        "is_today_claim": today_claim,
        "claim_details": sorted(d.split(":", 1)[1] for d in claim_details),
        "detail_confirmed_count": len(detail_confirmed),
        "debunking_count": len(debunking),
        "debunking_evidence": debunking,
        "recent_supporting_count": len(recent_supporting),
        "total_articles": len(related_articles),
        "related_articles": len(supporting),
        "unrelated_articles": len(unrelated),
        "outdated_matches_count": len(outdated_matches),
        "supporting_evidence": supporting,
        "unrelated_evidence": unrelated
    }