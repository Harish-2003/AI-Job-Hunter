import argparse, hashlib, html, json, os, re, time
from pathlib import Path
from datetime import datetime, timezone, timedelta
from urllib.request import Request, urlopen
from urllib.parse import urlparse
from urllib.error import HTTPError, URLError
from career_scraper import scrape_company

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT/'config.json').read_text())
STATE = ROOT/'data/state.json'

def request(url, payload=None, headers=None):
    req = Request(url, data=None if payload is None else json.dumps(payload).encode(), headers={'Content-Type':'application/json','User-Agent':'PersonalJobHunter/1.0', **(headers or {})})
    with urlopen(req, timeout=15) as r:
        return json.load(r)

def clean(s):
    return html.unescape(re.sub(r'<[^>]+>', ' ', html.unescape(s or '')))

def normalize(provider, company, j):
    if provider == 'greenhouse':
        title, loc, desc, url = j['title'], (j.get('location') or {}).get('name',''), j.get('content',''), j['absolute_url']
    elif provider == 'lever':
        c = j.get('categories') or {}
        title, loc, desc, url = j['text'], ', '.join(c.get('allLocations') or [c.get('location','')]), j.get('descriptionPlain',''), j.get('applyUrl') or j['hostedUrl']
    else:
        title, loc, desc, url = j['title'], j.get('location',''), j.get('descriptionPlain',''), j.get('applyUrl') or j['jobUrl']
    if urlparse(url).scheme != 'https': raise ValueError('Non-HTTPS job URL')
    return dict(id=hashlib.sha256(url.encode()).hexdigest()[:16], company=company, title=title, location=loc, description=clean(desc), url=url)

def fetch(provider, company):
    urls={'greenhouse':f'https://boards-api.greenhouse.io/v1/boards/{company}/jobs?content=true','lever':f'https://api.lever.co/v0/postings/{company}?mode=json','ashby':f'https://api.ashbyhq.com/posting-api/job-board/{company}'}
    data=request(urls[provider]); rows=data if provider=='lever' else data['jobs']
    return [normalize(provider,company,j) for j in rows if j.get('isListed',True)]

INDIA = re.compile(r'\b(india|bengaluru|bangalore|hyderabad|chennai|pune|mumbai|delhi|noida|gurgaon|gurugram|kolkata|kochi|ahmedabad|visakhapatnam|trivandrum|thiruvananthapuram|coimbatore|jaipur|indore|bhubaneswar|mysuru|mysore|chandigarh|lucknow|nagpur|vadodara|surat)\b',re.I)
# Common software-development roles; not unrelated IT, management or analyst roles.
TECH = re.compile(
    r'\b(?:software (?:development )?engineer|software developer|'
    r'software engineering intern|sde(?:\s*[1-3i]+)?|'
    r'java (?:developer|engineer|intern)|python (?:developer|engineer|intern)|'
    r'backend|back.end|frontend|front.end|full.stack|full stack|'
    r'web developer|web engineer|application developer|'
    r'ai engineer|ai developer|ai intern|generative ai|genai|agentic ai|'
    r'machine learning|ml engineer|mlops|'
    r'data engineer|data scientist|'
    r'devops engineer|cloud engineer|site reliability engineer|sre|'
    r'qa engineer|quality assurance engineer|test engineer|'
    r'automation tester|automation engineer|'
    r'android developer|ios developer|mobile developer|'
    r'react developer|angular developer|node\.?js developer|'
    r'product engineer|platform engineer|'
    r'graduate engineer trainee|ai agent(?:s| engineer| developer)?|'
    r'autonomous ai|sap(?:\s+(?:abap|basis|fico|fi|co|mm|sd|hana|s/4hana|bw|bpc|consultant|developer|engineer|technical consultant|functional consultant))?|'
    r'abap developer|abap consultant)\b', re.I
)
MIN_YEARS = CONFIG.get('min_experience_years', 0)
MAX_YEARS = CONFIG.get('max_experience_years', 6)

def experience_bounds(title, description):
    """Extract a rough required experience interval; None if not specified."""
    text = title + ' ' + description
    ranges = re.findall(
        r'(?<!\d)(\d{1,2})\s*(?:-|–|to)\s*(\d{1,2})\s*(?:years?|yrs?)\b', text, re.I
    )
    if ranges:
        low, high = min(((int(a), int(b)) for a, b in ranges), key=lambda pair: pair[0])
        return low, high
    plus = re.findall(r'(?<!\d)(\d{1,2})\s*\+\s*(?:years?|yrs?)\b', text, re.I)
    if plus:
        return min(map(int, plus)), None
    direct = re.findall(
        r'(?<!\d)(\d{1,2})\s*(?:years?|yrs?)\s+(?:of\s+)?'
        r'(?:(?:relevant|professional|work|industry)\s+)?experience\b', text, re.I
    )
    if direct:
        return min(map(int, direct)), None
    return None


def experience(title, description):
    text = title + ' ' + description
    match = re.search(r'(?<!\d)(\d{1,2})\s*(?:-|–|to)\s*(\d{1,2})\s*(?:years?|yrs?)\b',text,re.I)
    if match: return f'{match[1]}–{match[2]} years (mentioned)'
    match = re.search(r'(?<!\d)(\d{1,2})\s*\+\s*(?:years?|yrs?)\b',text,re.I)
    if match: return f'{match[1]}+ years (mentioned)'
    match = re.search(r'(?<!\d)(\d{1,2})\s*(?:years?|yrs?)\b.{0,45}\b(?:experience|industry|professional)\b',text,re.I)
    if match: return f'{match[1]} years (mentioned)'
    if re.search(r'\b(intern|internship|graduate trainee)\b',title,re.I): return 'Internship / entry level (verify)'
    if re.search(r'\b(fresher|new grad|graduate engineer|entry.level)\b',title,re.I): return 'Fresher / entry level (verify)'
    return 'Not specified'

def is_india_location(location):
    """Require an explicit Indian country or recognized Indian city.

    Remote/global/unspecified locations alone do not qualify. If the location
    names a foreign country but not India explicitly, don't infer India from
    a city name that could be shared with another country.
    """
    if not isinstance(location, str) or not location.strip():
        return False
    if re.search(r'\b(?:india)\b', location, re.I):
        return True
    if re.search(r'\b(?:united states|usa|u\.s\.a\.|united kingdom|uk|canada|australia|germany|france|singapore|uae|united arab emirates|netherlands)\b', location, re.I):
        return False
    return INDIA.search(location) is not None


def select_job(job):
    """Keep only India-based technical openings, with no experience limit."""
    if not job.get('title') or not job.get('company'):
        return None
    # Technical roles in India only; years of experience remain unrestricted.
    if not TECH.search(job['title']):
        return None
    if not is_india_location(job.get('location')):
        return None
    url = job.get('url', '')
    if urlparse(url).scheme != 'https' or not urlparse(url).hostname:
        return None
    description = job.get('description') or ''
    title = job['title']
    text = description + ' ' + title
    skills = [s for s in CONFIG.get('skills', [])
              if re.search(r'(?<!\w)' + re.escape(s) + r'(?!\w)', text, re.I)]
    match = re.search(
        r'(?:₹|INR\s*)?\s*(\d+(?:\.\d+)?)\s*(?:[-–]\s*(\d+(?:\.\d+)?)\s*)?'
        r'(?:LPA|lakhs?\s+per\s+annum)\b',
        description, re.I,
    )
    salary = 'Not disclosed'
    if match:
        low, high = float(match[1]), float(match[2] or match[1])
        salary = (f'{low:g}–{high:g}' if low != high else f'{low:g}') + ' LPA (mentioned)'
    return dict(job, skills=skills,
                experience=experience(title, description), salary=salary,
                location=job.get('location') or 'Not specified')


def preferred_experience_year(job):
    """Experience ascending: 0, 1, 2, ... ; unspecified or ambiguous last."""
    bounds = experience_bounds(job['title'], job.get('description') or '')
    if bounds is not None:
        return (0, bounds[0], bounds[1] if bounds[1] is not None else bounds[0])
    # Internship/graduate titles imply entry-level, but do not assert 0 years.
    if re.search(r'\b(?:intern|internship|graduate trainee|new grad|fresher|entry.level)\b',
                 job['title'], re.I):
        return (1, 0, 0)
    return (2, 0, 0)


def daily_order_key(value, day):
    """Stable pseudo-random order for one day, different on subsequent days."""
    return hashlib.sha256(f'{day}:{value}'.encode('utf-8')).hexdigest()


def unique_companies_ordered(jobs, limit=None, day=None, strict=False, check_link=None):
    """One per company first; then round-robin extras until limit.

    Pick one opening per company before filling remaining slots fairly.
    Sort by stated minimum years ascending; rotate ties daily.
    """
    day = day or datetime.now(timezone.utc).date().isoformat()
    groups = {}
    for job in jobs:
        company = ' '.join(job['company'].casefold().split())
        groups.setdefault(company, []).append(job)
    for company, openings in groups.items():
        openings.sort(key=lambda j: (
            preferred_experience_year(j),
            daily_order_key(j['id'], day),
        ))

    # First pass guarantees a chance for every company with an eligible job.
    companies = sorted(groups, key=lambda name: (
        preferred_experience_year(groups[name][0]),
        daily_order_key(name, day),
    ))
    result = []
    cap = float('inf') if limit is None else limit
    if cap <= 0:
        return sorted(result, key=lambda j: (preferred_experience_year(j), daily_order_key(j['id'], day)))
    for company in companies:
        if check_link:
            groups[company] = [j for j in groups[company] if check_link(j['url'])] if not strict else next(([j] for j in groups[company] if check_link(j['url'])), [])
        if not groups[company]:
            continue
        result.append(groups[company].pop(0))
        if len(result) >= cap:
            return sorted(result, key=lambda j: (preferred_experience_year(j), daily_order_key(j['id'], day)))

    if strict:
        return sorted(result, key=lambda j: (preferred_experience_year(j), daily_order_key(j['id'], day)))
    # Second pass fills remaining slots fairly, rather than letting a board
    # with many listings monopolize the entire digest.
    while len(result) < cap:
        available = [name for name in companies if groups[name]]
        if not available:
            break
        available.sort(key=lambda name: (
            preferred_experience_year(groups[name][0]),
            daily_order_key(name, day),
        ))
        for company in available:
            result.append(groups[company].pop(0))
            if len(result) >= cap:
                return sorted(result, key=lambda j: (preferred_experience_year(j), daily_order_key(j['id'], day)))
    return sorted(result, key=lambda j: (preferred_experience_year(j), daily_order_key(j['id'], day)))


def format_job(job):
    skills = ', '.join(job['skills'][:12]) or 'Not specified'
    if len(job['skills'])>12: skills += ', ...'
    return (f"🚀 {job['title']}\n🏢 Company: {job['company']}\n📍 Location: {job['location']}\n"
            f"💼 Experience: {job['experience']}\n🛠 Skills mentioned: {skills}\n"
            f"💰 Salary: {job['salary']}\nVerify details on the employer's page.")

def telegram(method, payload):
    token = os.environ['TELEGRAM_BOT_TOKEN']
    for attempt in range(4):
        delay = 2 ** attempt
        try:
            result = request(f'https://api.telegram.org/bot{token}/{method}', payload)
            if result.get('ok'):
                return result['result']
            if result.get('error_code') != 429:
                raise RuntimeError('Telegram rejected request')
            delay = max(delay, result.get('parameters', {}).get('retry_after', 0))
        except HTTPError as exc:
            if exc.code != 429 and not 500 <= exc.code < 600:
                raise RuntimeError(f'Telegram HTTP {exc.code}') from None
            if exc.code == 429:
                try:
                    delay = max(delay, json.load(exc).get('parameters', {}).get('retry_after', 0))
                except (ValueError, OSError, TypeError):
                    pass
                try:
                    delay = max(delay, int(exc.headers.get('Retry-After', 0)))
                except (ValueError, TypeError, AttributeError):
                    pass
        except (URLError, TimeoutError, ConnectionError):
            pass
        if attempt == 3 or delay > 60:
            raise RuntimeError('Telegram delivery retries exhausted') from None
        time.sleep(delay)


def send(text, buttons=None):
    payload={'chat_id':os.environ['TELEGRAM_CHAT_ID'],'text':text[:3900],'disable_web_page_preview':True}
    if buttons: payload['reply_markup']={'inline_keyboard':buttons}
    return telegram('sendMessage',payload)

def save(state):
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,indent=2)); tmp.replace(STATE)

def export_instagram_jobs(jobs, path=ROOT/'data/instagram_jobs.json', now=None):
    """Retain each eligible listing for seven days from first discovery."""
    now = now or datetime.now(timezone.utc)
    previous = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    archive = {}
    known = {}
    for item in previous.get('jobs', []):
        first = item.get('first_seen', previous.get('generated_at', now.isoformat()))
        known[item['id']] = first
        if now - datetime.fromisoformat(first) < timedelta(days=7):
            archive[item['id']] = dict(item, first_seen=first)
    # Tombstones prevent continuously listed roles from resetting their week.
    known.update(previous.get('first_seen_by_id', {}))
    for j in jobs:
        first = known.setdefault(j['id'], now.isoformat())
        if now - datetime.fromisoformat(first) >= timedelta(days=7):
            continue
        archive[j['id']] = {key: j[key] for key in (
            'id', 'company', 'title', 'location', 'url', 'experience', 'salary', 'skills'
        )}
        archive[j['id']]['first_seen'] = first
    payload = {'generated_at': now.isoformat(), 'source': 'AI-Job-Hunter',
               'jobs': list(archive.values()), 'first_seen_by_id': known}
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + chr(10), encoding='utf-8')
    temp.replace(path)


def export_scrape_report(sources, path=ROOT/'data/scrape_report.json'):
    """Public source-level diagnostics, without storing full job descriptions."""
    payload = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'career_pages': sources,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8')


def valid_application_link(url):
    try:
        with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=10) as response:
            return 200 <= response.status < 300 and response.geturl().startswith('https://')
    except (OSError, ValueError):
        return False

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--dry-run',action='store_true')
    args=p.parse_args()
    state=json.loads(STATE.read_text())
    candidates={}; active_jobs={}; failures=0; successes=0
    career_report=[]
    for provider, companies in CONFIG['boards'].items():
        for company in companies:
            try:
                rows=fetch(provider,company)
                print(f'{provider}/{company}: fetched {len(rows)} postings')
                for job in rows:
                    selected = select_job(job)
                    if selected:
                        active_jobs[job['id']] = selected
                        if job['id'] not in state['jobs']:
                            candidates[job['id']] = selected
                successes+=1
            except Exception as e:
                failures+=1; print('FAILED',provider,company,type(e).__name__,str(e))
            time.sleep(.5)
    # Every scheduled or manual run checks all permitted configured career pages.
    for source in CONFIG.get('career_pages', []):
        try:
            rows = scrape_company(source)
            print(f"career/{source['company']}: extracted {len(rows)} postings")
            matching = sum(select_job(job) is not None for job in rows)
            career_report.append({
                'source': source['company'], 'extracted': len(rows),
                'matching': matching, 'status': 'checked',
                'examples': [
                    {'company': j['company'], 'title': j['title'], 'url': j['url']}
                    for j in rows[:5]
                ],
            })
            for job in rows:
                selected = select_job(job)
                if selected:
                    active_jobs[job['id']] = selected
                    if job['id'] not in state['jobs']:
                        candidates[job['id']] = selected
            successes += 1
        except Exception as e:
            failures += 1
            print('FAILED career', source['company'], type(e).__name__, str(e))
            career_report.append({
                'source': source['company'], 'extracted': 0,
                'matching': 0, 'status': 'error', 'error': type(e).__name__,
            })
        time.sleep(1)
    if not args.dry_run: export_scrape_report(career_report)
    if not successes: raise RuntimeError('All job boards failed')
    jobs=unique_companies_ordered(candidates.values(), CONFIG['max_alerts'], strict=True, check_link=valid_application_link)
    if not args.dry_run:
        export_instagram_jobs(unique_companies_ordered(active_jobs.values(), CONFIG['max_instagram_jobs'], strict=True, check_link=valid_application_link))
    summary=f'Daily job hunt: {len(candidates)} unseen jobs from configured sources; showing {len(jobs)}. Boards OK: {successes}; failed: {failures}.'
    print(summary)
    delivery_failed = False
    if not args.dry_run:
        try:
            send(summary)
        except RuntimeError:
            print('Telegram summary delivery failed')
            delivery_failed = True
    for j in jobs:
        msg=format_job(j)
        if args.dry_run: print(msg,j['url']); continue
        try:
            send(msg,[[{'text':'View Job','url':j['url']}]])
        except RuntimeError:
            print(f"Telegram delivery failed for {j['id']}; eligible for retry next run")
            delivery_failed = True
            continue
        state['jobs'][j['id']]={k:j[k] for k in ('title','company','url')}
        state['jobs'][j['id']]['status']='notified'
        save(state)
        time.sleep(3.2)
    if delivery_failed:
        raise RuntimeError('Some Telegram notifications failed; successful deliveries saved')

if __name__=='__main__': main()
