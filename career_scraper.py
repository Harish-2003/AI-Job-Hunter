"""Robots-aware extraction of public JobPosting structured career-page data."""
import hashlib
import html
import json
import re
from html.parser import HTMLParser
from urllib.parse import urlparse, urljoin
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree
from directory_scraper import parse_directory_cards

USER_AGENT = "AI-Job-Hunter/1.0 (public career listings; scheduled checks)"
MAX_PAGES_PER_COMPANY = 12


class JobDataParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_script = False
        self.script_text = []
        self.documents = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "script" and "ld+json" in attributes.get("type", "").lower():
            self.in_script = True
            self.script_text = []

    def handle_data(self, data):
        if self.in_script:
            self.script_text.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.in_script:
            try:
                self.documents.append(json.loads("".join(self.script_text)))
            except (TypeError, ValueError):
                pass
            self.in_script = False


def postings_in(value):
    if isinstance(value, list):
        for item in value:
            yield from postings_in(item)
    elif isinstance(value, dict):
        types = value.get("@type", [])
        if isinstance(types, str):
            types = [types]
        if "JobPosting" in types:
            yield value
        if "@graph" in value:
            yield from postings_in(value["@graph"])


def as_text(value):
    if isinstance(value, str):
        return html.unescape(re.sub(r"<[^>]+>", " ", value)).strip()
    return ""


def location_text(value):
    if isinstance(value, list):
        return ", ".join(filter(None, (location_text(v) for v in value)))
    if isinstance(value, dict):
        if "name" in value and len(value) <= 2:
            return as_text(value.get("name"))
        address = value.get("address", value)
        if isinstance(address, dict):
            return ", ".join(filter(None, [
                as_text(address.get("addressLocality")),
                as_text(address.get("addressRegion")),
                location_text(address.get("addressCountry"))
            ]))
        return as_text(address)
    return as_text(value)


def parse_jobpostings(page_html, page_url, company):
    """Extract only JobPosting JSON-LD with title, description and location."""
    parser = JobDataParser()
    parser.feed(page_html)
    jobs = []
    for doc in parser.documents:
        for posting in postings_in(doc):
            title = as_text(posting.get("title"))
            desc = as_text(posting.get("description"))
            location = location_text(posting.get("jobLocation"))
            if not location:
                location = location_text(posting.get("applicantLocationRequirements"))
            url = posting.get("url") or page_url
            url = urljoin(page_url, url) if isinstance(url, str) else page_url
            if not (title and urlparse(url).scheme == "https" and urlparse(url).hostname):
                continue
            jobs.append({
                "id": hashlib.sha256(url.encode()).hexdigest()[:16],
                "company": company,
                "title": title,
                "location": location,
                "description": desc,
                "url": url
            })
    return jobs


def fetch_html(url, timeout=6):
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with urlopen(req, timeout=timeout) as response:
        content_type = response.headers.get("Content-Type", "")
        if content_type and "text/html" not in content_type:
            raise ValueError("Non-HTML career page")
        return response.read(2_000_000).decode("utf-8", errors="replace")


def permitted(url, robot_cache):
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    if host not in robot_cache:
        rules = RobotFileParser()
        rules.set_url(f"https://{host}/robots.txt")
        try:
            rules.read()
            robot_cache[host] = rules
        except Exception:
            robot_cache[host] = None
    rules = robot_cache[host]
    return rules is not None and rules.can_fetch(USER_AGENT, url)


def discover_job_urls(source, robots_cache, log=print):
    """Discover a small sample via public sitemaps without following site links."""
    host = urlparse(source["homepage"]).hostname
    if not host:
        return []
    if not permitted(source["homepage"], robots_cache):
        return []
    rules = robots_cache.get(host)
    discovered_maps = rules.site_maps() if rules else None
    candidates = list(discovered_maps or [])
    candidates.append(f"https://{host}/sitemap.xml")
    seen_maps, found, seen_jobs = set(), [], set()
    index = 0
    while index < len(candidates) and index < 8:
        sitemap_url = candidates[index]
        index += 1
        if sitemap_url in seen_maps or urlparse(sitemap_url).hostname != host:
            continue
        seen_maps.add(sitemap_url)
        if not permitted(sitemap_url, robots_cache):
            continue
        try:
            req = Request(sitemap_url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=5) as response:
                data = response.read(2_000_000)
            root = ElementTree.fromstring(data)
            locations = [node.text.strip() for node in root.iter()
                         if node.tag.endswith("loc") and node.text]
            for link in locations[:1500]:
                if urlparse(link).hostname != host:
                    continue
                # Sitemap indexes often point to job-specific sitemaps.
                if link.endswith(".xml") and len(candidates) < 8:
                    candidates.append(link)
                elif re.search(r"/(?:job|jobs|position|positions)/", urlparse(link).path, re.I):
                    if link not in seen_jobs:
                        seen_jobs.add(link)
                        found.append(link)
                        if len(found) >= 18:
                            return found
        except Exception as error:
            log(f"SKIP sitemap {source['company']}: {type(error).__name__}")
    return found


def scrape_company(source, log=print):
    """Check a capped list of curated career URLs when robots permits access."""
    cache = {}
    jobs = {}
    allowed_host = urlparse(source["homepage"]).hostname
    urls = list(dict.fromkeys(source.get("seeds", []) + discover_job_urls(source, cache, log)))
    for url in urls[:MAX_PAGES_PER_COMPANY]:
        if urlparse(url).hostname != allowed_host:
            log(f"SKIP {source['company']}: URL outside company careers domain")
            continue
        if not permitted(url, cache):
            log(f"SKIP {source['company']}: disallowed or unknown robots permission")
            continue
        try:
            page = fetch_html(url)
            parsed = parse_jobpostings(page, url, source["company"])
            if source.get("kind") == "startup-directory":
                default_location = ("Hyderabad, India" if "hyderabad" in source["company"].lower()
                                    else "Bengaluru, India" if "bangalore" in source["company"].lower()
                                    else "")
                parsed.extend(parse_directory_cards(
                    page, url, source["company"], default_location=default_location))
            log(f"Career page {source['company']} {url}: {len(parsed)} job records")
            for job in parsed:
                jobs[job["id"]] = job
        except Exception as error:
            log(f"FAILED career page {source['company']}: {type(error).__name__}: {error}")
    log(f"Career page {source['company']}: {len(jobs)} structured jobs")
    return list(jobs.values())
