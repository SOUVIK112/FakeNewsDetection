
import requests
import socket
import ipaddress
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
    )
}

MAX_PAGE_SIZE = 5 * 1024 * 1024  # 5 MB


def validate_public_url(url):
    """Allow HTTP/HTTPS URLs that resolve to public IP addresses."""

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS URLs are supported.")

    if not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Invalid URL.")

    hostname = parsed.hostname

    # Reject localhost and local network names.
    if hostname.lower() == "localhost" or hostname.endswith(".local"):
        raise ValueError("Local network URLs are not allowed.")

    try:
        addresses = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        raise ValueError("Could not find the website.")

    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])

        if not ip.is_global:
            raise ValueError("Private or local network URLs are not allowed.")

    return parsed


def download_page(url):
    """Download a webpage while checking redirects and page size."""

    current_url = url

    for _ in range(4):
        validate_public_url(current_url)

        try:
            response = requests.get(
                current_url,
                headers=HEADERS,
                timeout=15,
                allow_redirects=False,
                stream=True
            )
        except requests.RequestException as error:
            raise ValueError(f"Could not access the webpage: {error}")

        if response.is_redirect:
            location = response.headers.get("Location")
            response.close()

            if not location:
                raise ValueError("Invalid website redirect.")

            current_url = urljoin(current_url, location)
            continue

        if response.status_code != 200:
            response.close()
            raise ValueError(
                f"Website returned status code {response.status_code}."
            )

        content_type = response.headers.get("Content-Type", "").lower()

        if "text/html" not in content_type:
            response.close()
            raise ValueError("The URL does not contain an HTML webpage.")

        content = bytearray()

        try:
            for chunk in response.iter_content(chunk_size=8192):
                content.extend(chunk)

                if len(content) > MAX_PAGE_SIZE:
                    raise ValueError("The webpage is too large to process.")
        finally:
            response.close()

        return bytes(content)

    raise ValueError("Too many website redirects.")


def extract_article(url):
    """Extract the title and readable article text from a news URL."""

    validate_public_url(url)

    html = download_page(url)

    soup = BeautifulSoup(html, "html.parser")

    # Remove elements that do not contain useful article text.
    for element in soup([
        "script",
        "style",
        "nav",
        "footer",
        "header",
        "aside",
        "form",
        "noscript"
    ]):
        element.decompose()

    # Extract title.
    title = ""

    if soup.title:
        title = soup.title.get_text(" ", strip=True)

    if not title:
        heading = soup.find("h1")
        if heading:
            title = heading.get_text(" ", strip=True)

    # Try to find the main article section.
    article = soup.find("article")

    if not article:
        article = soup.find("main")

    if not article:
        article = soup.body or soup

    paragraphs = article.find_all("p")

    article_text = "\n".join(
        paragraph.get_text(" ", strip=True)
        for paragraph in paragraphs
        if len(paragraph.get_text(strip=True)) > 30
    )

    if len(article_text.split()) < 30:
        raise ValueError(
            "Could not extract enough article text. "
            "The website may block automated access or use JavaScript."
        )

    if not title:
        title = "Title not available"

    return {
        "title": title,
        "article_text": article_text,
        "word_count": len(article_text.split())
    }
