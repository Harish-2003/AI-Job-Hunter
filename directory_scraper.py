"""Extract visible public job cards from startup directories.

Unlike JobPosting JSON-LD, directory cards often expose no years-of-experience
field. Only cards with a direct HTTPS Apply link, a title, and a company are
accepted. Experience remains unspecified unless the listing says otherwise.
"""
import hashlib
import re
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

JOB_TITLE = re.compile(r"\b(?:engineer|developer|architect|devops|data scientist|machine learning|ai |sap |software|sde|full.?stack|front.?end|back.?end|qa |tester|test engineer)\b", re.I)
BUTTON = re.compile(r"^(?:apply(?: now)?|view job|see role|job details|open role)\s*(?:↗|→|➜)?$", re.I)
YEAR = re.compile(r"\b\d{1,2}\s*(?:[-–]\s*\d{1,2}\s*)?(?:\+)?\s*(?:years?|yrs?)\b", re.I)
CARD_TAGS = ("article", "li", "div")


def plausible_company(text):
    value = text.strip()
    if not value or len(value) > 90:
        return False
    if re.search(r"\b(?:apply|hyderabad|bengaluru|bangalore|location|remote|full.time|hybrid|fintech|technology|deeptech|sector)\b", value, re.I):
        return False
    return True


def find_card(anchor):
    """Find the nearest modest-sized card with a job heading and Apply link."""
    parent = anchor.parent
    while parent is not None:
        if parent.name in CARD_TAGS:
            headings = parent.find_all(["h2", "h3", "h4", "h5", "h6"], limit=8)
            if headings and len(parent.get_text(" ", strip=True)) <= 1600:
                # Avoid treating the entire jobs grid as one posting.
                links = parent.find_all("a", href=True)
                apply_count = sum(bool(BUTTON.match(a.get_text(" ", strip=True))) for a in links)
                if apply_count == 1:
                    return parent
        parent = parent.parent
    return None


def parse_directory_cards(page_html, page_url, source_name, default_location=""):
    soup = BeautifulSoup(page_html, "html.parser")
    jobs = {}
    for anchor in soup.select("a[href]"):
        label = anchor.get_text(" ", strip=True)
        if not BUTTON.match(label):
            continue
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname:
            continue
        card = find_card(anchor)
        if card is None:
            continue
        head = card.find(["h2", "h3", "h4", "h5", "h6"])
        if head is None:
            continue
        title = head.get_text(" ", strip=True)
        if not JOB_TITLE.search(title):
            continue
        # Company is most often the text next to the logo, immediately below
        # the job title. Prefer explicit company metadata when available.
        company_node = card.select_one("[data-company], .company-name, [class*='companyName'], [class*='company-name']")
        company = (company_node.get("data-company") or company_node.get_text(" ", strip=True)) if company_node else ""
        if not company:
            strings = [s.strip() for s in card.stripped_strings if s.strip()]
            try:
                title_index = strings.index(title)
            except ValueError:
                title_index = -1
            for candidate in strings[title_index + 1:title_index + 5]:
                if plausible_company(candidate):
                    company = candidate
                    break
        if not company:
            continue
        visible = card.get_text(" ", strip=True)
        location = default_location
        if re.search(r"\b(?:hyderabad|telangana)\b", visible, re.I):
            location = "Hyderabad, India"
        elif re.search(r"\b(?:bengaluru|bangalore|karnataka)\b", visible, re.I):
            location = "Bengaluru, India"
        if not location:
            continue
        # A job may be listed on the directory without any stated experience
        # requirement. Do not manufacture one.
        description = visible[:1400]
        uid = hashlib.sha256(url.encode()).hexdigest()[:16]
        jobs[uid] = dict(id=uid, company=company, title=title, location=location,
                         description=description, url=url, source=source_name,
                         experience_unspecified=not bool(YEAR.search(description)))
    return list(jobs.values())
