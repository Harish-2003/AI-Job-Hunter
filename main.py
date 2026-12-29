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

# Recognize India, its states/UTs and common city-only ATS locations.
INDIA = re.compile(
    r'\b(?:india|andhra pradesh|arunachal pradesh|assam|bihar|chhattisgarh|goa|'
    r'gujarat|haryana|himachal pradesh|jharkhand|karnataka|kerala|madhya pradesh|'
    r'maharashtra|manipur|meghalaya|mizoram|nagaland|odisha|orissa|punjab|rajasthan|'
    r'sikkim|tamil nadu|telangana|tripura|uttar pradesh|uttarakhand|west bengal|'
    r'andaman(?: and nicobar)?|lakshadweep|ladakh|jammu(?: and kashmir)?|puducherry|pondicherry|'
    r'dadra and nagar haveli|daman and diu|delhi|chandigarh|'
    r'bengaluru|bangalore|hyderabad|chennai|pune|mumbai|bombay|noida|gurgaon|gurugram|'
    r'kolkata|calcutta|kochi|cochin|ahmedabad|visakhapatnam|vizag|trivandrum|'
    r'thiruvananthapuram|coimbatore|jaipur|indore|bhubaneswar|mysuru|mysore|lucknow|'
    r'nagpur|vadodara|baroda|surat|mangaluru|mangalore|vijayawada|tirupati|guntur|'
    r'rajahmundry|kakinada|srikakulam|warangal|madurai|salem|tiruchirappalli|trichy|'
    r'vellore|hosur|nashik|aurangabad|chhatrapati sambhajinagar|thane|navi mumbai|'
    r'faridabad|ghaziabad|greater noida|mohali|panchkula|dehradun|haridwar|'
    r'kanpur|varanasi|prayagraj|agra|meerut|patna|ranchi|jamshedpur|dhanbad|'
    r'raipur|bhilai|bhopal|gwalior|jabalpur|jodhpur|udaipur|kota|ajmer|'
    r'rajkot|gandhinagar|bharuch|anand|guwahati|shillong|imphal|siliguri|'
    r'durgapur|asansol|amritsar|ludhiana|jalandhar|srinagar|panaji|'
    r'calicut|kozhikode|thrissur|kottayam|kollam|alappuzha|cuttack|rourkela)\b', re.I)
# Broad IT occupational families, not a programming-language or skill whitelist.
TECH = re.compile(
    r'\b(?:software|sde|sdet|developer|programmer|backend|back.end|frontend|front.end|'
    r'full.stack|web (?:engineer|design|development|administrator)|application (?:engineer|'
    r'support|analyst|architect|consultant)|mobile engineer|android|ios|'
    r'ai|genai|generative ai|agentic|machine learning|mlops|ml engineer|'
    r'data (?:engineer|scientist|analyst|architect|platform|warehouse|quality|governance|'
    r'analytics|specialist|modeler|modeller|manager)|analytics (?:engineer|analyst|consultant)|'
    r'business intelligence|bi (?:developer|analyst|engineer|consultant)|'
    r'devops|devsecops|cloud|site reliability|sre|platform (?:engineer|architect|support)|'
    r'qa|quality assurance|software test|test (?:engineer|analyst|lead|manager|automation)|'
    r'automation (?:tester|engineer|developer|architect)|'
    r'it|information technology|information systems|helpdesk|help desk|service desk|'
    r'technical support|desktop support|production support|systems? (?:administrator|'
    r'engineer|analyst|architect|support|specialist|consultant|integrator|manager)|sysadmin|'
    r'network (?:engineer|administrator|architect|analyst|support|security|specialist|operations)|'
    r'database|dba|cybersecurity|cyber security|information security|infosec|security (?:engineer|'
    r'analyst|architect|consultant|operations|specialist)|soc analyst|penetration tester|'
    r'identity and access|iam|incident (?:response|manager)|'
    r'sap|abap|erp|crm|salesforce|servicenow|pega|oracle|workday|'
    r'technical (?:consultant|analyst|specialist|architect|lead|program manager|project manager|product manager|writer)|'
    r'solutions? (?:architect|engineer|consultant)|enterprise architect|'
    r'engineering manager|head of engineering|chief technology officer|cto|'
    r'digital (?:transformation|technology)|scrum master|agile coach|'
    r'business analyst|product (?:manager|owner|designer|engineer|analyst)|'
    r'ui|ux|user experience|interaction designer|'
    r'graduate engineer trainee|computer vision|robotic process automation|rpa|'
    r'infrastructure (?:engineer|architect|administrator|specialist|support)|'
    r'embedded (?:engineer|systems)|firmware|release (?:engineer|manager)|'
    r'technology (?:consultant|analyst|specialist|engineer|manager|lead)|'
    r'implementation (?:engineer|consultant|specialist)|integration (?:engineer|architect|consultant))\b', re.I)
# These aren't IT occupations simply because their titles mention IT or software.
NON_IT = re.compile(
    r'\b(?:sales|marketing|recruit(?:er|ment|ing)|human resources|hr|accountant|'
    r'account executive|customer success|business development|legal|'
    r'content marketing|financial analyst|finance manager|office administrator)\b', re.I)
# Explicit IT-technical terms distinguish hybrid job titles from non-IT titles.
TECH_OVERRIDE = re.compile(
    r'\b(?:engineer|developer|architect|programmer|sysadmin|dba|sdet|sre|'
    r'penetration tester|technical support)\b', re.I)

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
    if re.search(r'\b(?:india)\b', location, re.I) or location.strip() == 'IN':
        return True
    if re.search(r'\b(?:united states|usa|u\.s\.a\.|united kingdom|uk|canada|australia|germany|france|singapore|uae|united arab emirates|netherlands|pakistan|bangladesh|nepal|sri lanka|bhutan|afghanistan|china|japan|malaysia|indonesia)\b', location, re.I):
        return False
    return INDIA.search(location) is not None


def select_job(job):
    """Keep only India-based technical openings, with no experience limit."""
    if not job.get('title') or not job.get('company'):
        return None
    # Technical roles in India only; years of experience remain unrestricted.
    if not TECH.search(job['title']) or (NON_IT.search(job['title']) and not TECH_OVERRIDE.search(job['title'])):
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
    # Internship/graduate titles rank at entry level, but do not assert 0 years.
    if re.search(r'\b(?:intern|internship|graduate trainee|new grad|fresher|entry.level)\b',
                 job['title'], re.I):
        return (0, 0, 0)
    return (1, 0, 0)


def daily_order_key(value, day):
    """Stable pseudo-random order for one day, different on subsequent days."""
    return hashlib.sha256(f'{day}:{value}'.encode('utf-8')).hexdigest()


def company_key(name):
    key = re.sub(r'[^a-z0-9]+', '', name.casefold())
    return {'capgeminiindiajobsearch': 'capgemini'}.get(key, key) or name.casefold().strip()


def unique_companies_ordered(jobs, limit=None, day=None, check_link=None):
    """Pick the lowest-experience valid unseen role per company, strictly.

    Sort globally by experience first; rotate ties daily. Never fill spare
    slots with repeat companies, even if fewer than the requested limit exist.
    """
    day = day or datetime.now(timezone.utc).date().isoformat()
    ordered = sorted(jobs, key=lambda j: (
        preferred_experience_year(j), daily_order_key(j['id'], day),
    ))
    result, companies = [], set()
    for job in ordered:
        if limit is not None and len(result) >= limit:
            break
        company = company_key(job['company'])
        if company in companies:
            continue
        if check_link and not check_link(job['url']):
            continue
        result.append(job)
        companies.add(company)
    return result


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
    jobs=unique_companies_ordered(candidates.values(), CONFIG['max_alerts'], check_link=valid_application_link)
    if not args.dry_run:
        export_instagram_jobs(unique_companies_ordered(active_jobs.values(), CONFIG['max_instagram_jobs'], check_link=valid_application_link))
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
