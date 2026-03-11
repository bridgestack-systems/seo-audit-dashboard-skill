"""
SEO Analyzer - Core analysis logic for the SEO Audit Dashboard.
Crawls a given URL and produces a structured report with scores and recommendations.
"""

import re
import time
from collections import Counter
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; SEOAuditBot/1.0; +https://seo-audit-tool.example.com)"
    )
}
REQUEST_TIMEOUT = 15


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _score(value, thresholds):
    """
    Map a numeric value to a 0-100 score given a list of (threshold, score) pairs
    sorted from worst to best. Returns the score for the first threshold that value
    satisfies (value >= threshold).
    """
    for threshold, pts in thresholds:
        if value >= threshold:
            return pts
    return 0


def _clamp(val, lo=0, hi=100):
    return max(lo, min(hi, val))


# ---------------------------------------------------------------------------
# Fetch page
# ---------------------------------------------------------------------------

def fetch_page(url):
    """Fetch a URL and return (response, elapsed_seconds, error_message)."""
    try:
        start = time.perf_counter()
        resp = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT, allow_redirects=True)
        elapsed = time.perf_counter() - start
        resp.raise_for_status()
        return resp, elapsed, None
    except requests.exceptions.SSLError:
        return None, 0, "SSL certificate error – the site may have an invalid certificate."
    except requests.exceptions.ConnectionError:
        return None, 0, "Could not connect to the server. Check the URL and try again."
    except requests.exceptions.Timeout:
        return None, 0, f"Request timed out after {REQUEST_TIMEOUT}s."
    except requests.exceptions.HTTPError as exc:
        return None, 0, f"HTTP error: {exc.response.status_code} {exc.response.reason}"
    except requests.exceptions.RequestException as exc:
        return None, 0, str(exc)


# ---------------------------------------------------------------------------
# Individual checkers
# ---------------------------------------------------------------------------

def check_title(soup):
    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else ""
    length = len(title)
    issues = []
    recs = []

    if not title:
        score = 0
        issues.append("Missing <title> tag")
        recs.append("Add a descriptive <title> tag (50–60 characters recommended).")
    elif length < 30:
        score = 40
        issues.append(f"Title too short ({length} chars)")
        recs.append("Expand the title to 50–60 characters to improve click-through rates.")
    elif length > 60:
        score = 70
        issues.append(f"Title too long ({length} chars) – may be truncated in SERPs")
        recs.append("Shorten the title to under 60 characters to avoid SERP truncation.")
    else:
        score = 100

    return {
        "title": title,
        "length": length,
        "score": score,
        "issues": issues,
        "recommendations": recs,
    }


def check_meta_description(soup):
    meta = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
    desc = meta.get("content", "").strip() if meta else ""
    length = len(desc)
    issues = []
    recs = []

    if not desc:
        score = 0
        issues.append("Missing meta description")
        recs.append("Add a meta description (150–160 characters) summarising the page content.")
    elif length < 70:
        score = 45
        issues.append(f"Meta description too short ({length} chars)")
        recs.append("Expand your meta description to 150–160 characters for better SERP snippets.")
    elif length > 160:
        score = 65
        issues.append(f"Meta description too long ({length} chars) – may be truncated")
        recs.append("Trim the meta description to 160 characters to prevent SERP truncation.")
    else:
        score = 100

    return {
        "description": desc,
        "length": length,
        "score": score,
        "issues": issues,
        "recommendations": recs,
    }


def check_headings(soup):
    issues = []
    recs = []
    heading_data = {}

    for level in range(1, 7):
        tags = soup.find_all(f"h{level}")
        heading_data[f"h{level}"] = [t.get_text(strip=True) for t in tags]

    h1_count = len(heading_data["h1"])
    score = 100

    if h1_count == 0:
        score -= 50
        issues.append("No H1 tag found")
        recs.append("Add a single H1 tag that clearly describes the page's main topic.")
    elif h1_count > 1:
        score -= 25
        issues.append(f"Multiple H1 tags found ({h1_count}) – only one recommended")
        recs.append("Keep a single H1 tag per page to signal the primary topic to search engines.")

    if not any(heading_data.get(f"h{l}") for l in range(2, 7)):
        score -= 20
        issues.append("No subheadings (H2–H6) found")
        recs.append("Use H2–H4 subheadings to structure content and improve readability & crawlability.")

    score = _clamp(score)
    return {
        "headings": heading_data,
        "score": score,
        "issues": issues,
        "recommendations": recs,
    }


def check_images(soup):
    images = soup.find_all("img")
    total = len(images)
    missing_alt = [img for img in images if not img.get("alt", "").strip()]
    missing_count = len(missing_alt)
    issues = []
    recs = []

    if total == 0:
        score = 80  # no images to worry about
    elif missing_count == 0:
        score = 100
    else:
        ratio = missing_count / total
        score = _clamp(int((1 - ratio) * 100))
        issues.append(f"{missing_count} of {total} image(s) missing alt text")
        recs.append(
            "Add descriptive alt attributes to all images for accessibility and keyword relevance."
        )

    return {
        "total_images": total,
        "missing_alt": missing_count,
        "score": score,
        "issues": issues,
        "recommendations": recs,
    }


def check_links(soup, base_url):
    parsed_base = urlparse(base_url)
    base_domain = parsed_base.netloc

    all_anchors = soup.find_all("a", href=True)
    internal, external, broken_anchors = [], [], []

    for a in all_anchors:
        href = a["href"].strip()
        if not href or href.startswith("#") or href.startswith("mailto:") or href.startswith("tel:"):
            continue
        full_url = urljoin(base_url, href)
        parsed = urlparse(full_url)
        if parsed.netloc == base_domain or not parsed.netloc:
            internal.append(full_url)
        else:
            external.append(full_url)

    issues = []
    recs = []
    score = 100

    if not internal:
        score -= 30
        issues.append("No internal links found")
        recs.append("Add internal links to help search engines crawl your site and distribute PageRank.")

    if not external:
        score -= 10
        issues.append("No external links found")
        recs.append("Link to authoritative external sources to improve content credibility.")

    score = _clamp(score)
    return {
        "internal_count": len(internal),
        "external_count": len(external),
        "internal_links": internal[:20],
        "external_links": external[:10],
        "score": score,
        "issues": issues,
        "recommendations": recs,
    }


def check_page_speed(elapsed_seconds):
    """Heuristic score based on server response time."""
    issues = []
    recs = []

    if elapsed_seconds < 1.0:
        score = 100
    elif elapsed_seconds < 2.0:
        score = 85
    elif elapsed_seconds < 3.0:
        score = 65
        issues.append(f"Slow server response: {elapsed_seconds:.2f}s")
        recs.append("Optimise server response time – aim for under 200ms TTFB.")
    elif elapsed_seconds < 5.0:
        score = 40
        issues.append(f"Very slow server response: {elapsed_seconds:.2f}s")
        recs.append("Investigate server performance: enable caching, use a CDN, and optimise database queries.")
    else:
        score = 15
        issues.append(f"Extremely slow response: {elapsed_seconds:.2f}s")
        recs.append(
            "Critical performance issue. Consider upgrading hosting, enabling a CDN, and implementing aggressive caching."
        )

    return {
        "load_time": round(elapsed_seconds, 3),
        "score": score,
        "issues": issues,
        "recommendations": recs,
    }


def check_keywords(soup):
    """Compute simple keyword density from visible text."""
    STOP_WORDS = {
        "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "as", "is", "was", "are", "were", "be",
        "been", "being", "have", "has", "had", "do", "does", "did", "will",
        "would", "could", "should", "may", "might", "shall", "can", "this",
        "that", "these", "those", "it", "its", "i", "you", "he", "she", "we",
        "they", "what", "which", "who", "how", "not", "no", "so", "if", "up",
    }

    body = soup.find("body")
    text = body.get_text(separator=" ") if body else soup.get_text(separator=" ")
    words = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())
    total_words = len(words)
    filtered = [w for w in words if w not in STOP_WORDS]
    freq = Counter(filtered)
    top_keywords = [(word, count, round(count / total_words * 100, 2)) for word, count in freq.most_common(10)]

    issues = []
    recs = []

    if total_words < 300:
        score = 40
        issues.append(f"Low word count: {total_words} words")
        recs.append(
            "Aim for at least 600–1 000 words of substantive content. "
            "Thin content tends to rank poorly."
        )
    elif total_words < 600:
        score = 70
        issues.append(f"Moderate word count: {total_words} words")
        recs.append("Consider expanding content to 800+ words for better topical depth.")
    else:
        score = 100

    # Check for keyword stuffing (top word density > 5%)
    if top_keywords and top_keywords[0][2] > 5.0:
        score = _clamp(score - 20)
        issues.append(
            f"Possible keyword stuffing: '{top_keywords[0][0]}' appears {top_keywords[0][2]}% of the time"
        )
        recs.append("Reduce repetition of the top keyword to avoid over-optimisation penalties.")

    reading_time = max(1, round(total_words / 200))  # ~200 wpm

    return {
        "word_count": total_words,
        "reading_time_minutes": reading_time,
        "top_keywords": top_keywords,
        "score": score,
        "issues": issues,
        "recommendations": recs,
    }


def check_url_structure(url):
    parsed = urlparse(url)
    issues = []
    recs = []
    score = 100

    if parsed.scheme != "https":
        score -= 30
        issues.append("Page is served over HTTP (not HTTPS)")
        recs.append("Migrate to HTTPS immediately – it is a confirmed Google ranking factor.")

    path = parsed.path
    if re.search(r"[A-Z]", path):
        score -= 10
        issues.append("URL contains uppercase letters")
        recs.append("Use all-lowercase URLs to avoid duplicate-content issues from case variations.")

    if "_" in path:
        score -= 5
        issues.append("URL contains underscores")
        recs.append("Replace underscores with hyphens in URL slugs – Google treats hyphens as word separators.")

    if re.search(r"\.(php|asp|aspx|cfm)\b", path):
        score -= 5
        issues.append("URL exposes a file extension")
        recs.append("Use clean, extension-free URLs where possible (e.g., /about instead of /about.php).")

    if len(path.split("/")) > 6:
        score -= 5
        issues.append("URL path is deeply nested (more than 4 levels deep)")
        recs.append("Flatten URL structure to 3–4 levels deep for better crawl efficiency.")

    score = _clamp(score)
    return {
        "url": url,
        "scheme": parsed.scheme,
        "score": score,
        "issues": issues,
        "recommendations": recs,
    }


def check_technical_seo(soup, response, base_url):
    issues = []
    recs = []
    score = 100
    details = {}

    # Canonical tag
    canonical = soup.find("link", rel="canonical")
    details["canonical"] = canonical["href"] if canonical and canonical.get("href") else None
    if not canonical:
        score -= 15
        issues.append("No canonical tag found")
        recs.append("Add a <link rel='canonical'> tag to prevent duplicate-content issues.")

    # Meta robots
    robots_meta = soup.find("meta", attrs={"name": re.compile(r"^robots$", re.I)})
    details["robots_meta"] = robots_meta.get("content", "") if robots_meta else None
    if robots_meta and "noindex" in (robots_meta.get("content", "").lower()):
        score -= 40
        issues.append("Page has noindex directive – it will not appear in search results")
        recs.append("Remove 'noindex' from the robots meta tag if you want this page indexed.")

    # Meta refresh
    refresh = soup.find("meta", attrs={"http-equiv": re.compile(r"^refresh$", re.I)})
    details["meta_refresh"] = refresh.get("content", "") if refresh else None
    if refresh:
        score -= 10
        issues.append("Meta refresh redirect detected")
        recs.append("Replace meta-refresh redirects with proper 301 HTTP redirects.")

    # Open Graph tags
    og_title = soup.find("meta", property="og:title")
    og_desc = soup.find("meta", property="og:description")
    details["og_title"] = og_title.get("content", "") if og_title else None
    details["og_description"] = og_desc.get("content", "") if og_desc else None
    if not og_title:
        score -= 5
        issues.append("Missing og:title Open Graph tag")
        recs.append("Add og:title and og:description for better social media sharing previews.")

    # Viewport meta (mobile-friendliness)
    viewport = soup.find("meta", attrs={"name": re.compile(r"^viewport$", re.I)})
    details["viewport"] = viewport.get("content", "") if viewport else None
    if not viewport:
        score -= 10
        issues.append("Missing viewport meta tag")
        recs.append("Add <meta name='viewport' content='width=device-width, initial-scale=1'> for mobile-friendliness.")

    # Lang attribute
    html_tag = soup.find("html")
    details["lang"] = html_tag.get("lang") if html_tag else None
    if not details["lang"]:
        score -= 5
        issues.append("Missing lang attribute on <html> tag")
        recs.append("Add a lang attribute (e.g., <html lang='en'>) to help search engines identify the page language.")

    # robots.txt
    parsed = urlparse(base_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        rb = requests.get(robots_url, headers=HEADERS, timeout=8)
        details["robots_txt_status"] = rb.status_code
        details["robots_txt_url"] = robots_url
        if rb.status_code == 200:
            details["robots_txt_content"] = rb.text[:500]
        else:
            score -= 5
            issues.append(f"robots.txt not found (HTTP {rb.status_code})")
            recs.append("Create a robots.txt file at the root of your domain.")
    except Exception:
        details["robots_txt_status"] = None
        issues.append("Could not fetch robots.txt")
        recs.append("Ensure robots.txt is accessible at the root of your domain.")

    score = _clamp(score)
    return {
        "details": details,
        "score": score,
        "issues": issues,
        "recommendations": recs,
    }


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def analyze(url):
    """
    Full SEO analysis of a URL.
    Returns a dict with scores, issues, recommendations, and metadata.
    """
    # Normalize URL
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    response, elapsed, error = fetch_page(url)
    if error:
        return {"error": error, "url": url}

    # Use the final URL after redirects
    final_url = response.url

    try:
        soup = BeautifulSoup(response.text, "lxml")
    except Exception:
        soup = BeautifulSoup(response.text, "html.parser")

    title_result = check_title(soup)
    meta_result = check_meta_description(soup)
    headings_result = check_headings(soup)
    images_result = check_images(soup)
    links_result = check_links(soup, final_url)
    speed_result = check_page_speed(elapsed)
    keywords_result = check_keywords(soup)
    url_result = check_url_structure(final_url)
    technical_result = check_technical_seo(soup, response, final_url)

    # Category scores
    category_scores = {
        "Title Tag": title_result["score"],
        "Meta Description": meta_result["score"],
        "Heading Structure": headings_result["score"],
        "Image Optimisation": images_result["score"],
        "Link Profile": links_result["score"],
        "Page Speed": speed_result["score"],
        "Content Quality": keywords_result["score"],
        "URL Structure": url_result["score"],
        "Technical SEO": technical_result["score"],
    }

    overall_score = round(sum(category_scores.values()) / len(category_scores))

    # Aggregate all recommendations
    all_recommendations = []
    for section in [
        title_result, meta_result, headings_result, images_result,
        links_result, speed_result, keywords_result, url_result, technical_result,
    ]:
        all_recommendations.extend(section.get("recommendations", []))

    def grade(score):
        if score >= 90:
            return "A"
        elif score >= 75:
            return "B"
        elif score >= 60:
            return "C"
        elif score >= 40:
            return "D"
        return "F"

    return {
        "url": final_url,
        "overall_score": overall_score,
        "grade": grade(overall_score),
        "category_scores": category_scores,
        "title": title_result,
        "meta_description": meta_result,
        "headings": headings_result,
        "images": images_result,
        "links": links_result,
        "speed": speed_result,
        "keywords": keywords_result,
        "url_structure": url_result,
        "technical": technical_result,
        "all_recommendations": all_recommendations,
        "status_code": response.status_code,
        "content_type": response.headers.get("content-type", ""),
        "page_size_kb": round(len(response.content) / 1024, 1),
    }
