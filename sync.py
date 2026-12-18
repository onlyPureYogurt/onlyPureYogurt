"""Fetch ordered public pins using GitHub Actions or a public profile snapshot."""
import json, os, re, sys
from pathlib import Path
from urllib.request import Request, urlopen
from html import unescape

def fetch(url, **opts):
    with urlopen(Request(url, **opts), timeout=30) as response:
        return response.read().decode()

def public_pins(page):
    if re.search(r'>\s*Popular repositories\s*<', page):
        return []
    if not re.search(r'>\s*Pinned\s*<', page):
        raise ValueError('Cannot identify pinned section')
    pins = []
    for card in page.split('class="pinned-item-list-item-content">')[1:]:
        card = card.split('</li>',1)[0]
        link = re.search(r'href="/([\w.-]+/[\w.-]+)"',card)
        if not link:
            continue
        desc = re.search(r'<p class="pinned-item-desc[^"]*">(.*?)</p>',card,re.S)
        lang = re.search(r'itemprop="programmingLanguage">([^<]+)',card)
        def count(kind):
            n = re.search(r'/'+kind+r'"[^>]*>(.*?)</a>',card,re.S)
            if not n:
                return 0
            return re.sub('<[^>]+>', '', n[1]).strip()
        pins.append(dict(nameWithOwner=link[1],description=unescape(re.sub('<[^>]+>','',desc[1])).strip() if desc else '',
                         primaryLanguage={'name':lang[1]} if lang else None,
                         stargazerCount=count('stargazers'), forkCount=count('forks')))
    if not pins:
        raise ValueError('No readable pinned repositories')
    return pins[:2]

def sync():
    token=os.getenv('GH_TOKEN')
    if token:
        query='''{user(login:"onlyPureYogurt"){
          pinnedItems(first:6, types:[REPOSITORY]){nodes{... on Repository{
            isPrivate nameWithOwner description primaryLanguage{name} stargazerCount forkCount
          }}}
          contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionLevel}}}}
        }}'''
        result=json.loads(fetch('https://api.github.com/graphql',
            headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},
            data=json.dumps({'query':query}).encode()))
        if result.get('errors'):
            raise RuntimeError(result['errors'])
        user=result['data']['user']
        pins=[p for p in user['pinnedItems']['nodes'] if not p['isPrivate']][:2]
        levels=['NONE','FIRST_QUARTILE','SECOND_QUARTILE','THIRD_QUARTILE','FOURTH_QUARTILE']
        weeks=user['contributionsCollection']['contributionCalendar']['weeks']
        days={d['date']:str(levels.index(d['contributionLevel'])) for w in weeks for d in w['contributionDays']}
        if len(days)<182:
            raise ValueError('Incomplete calendar')
        Path('calendar.json').write_text(json.dumps(days,indent=1))
    else:
        page=Path(sys.argv[1]).read_text() if len(sys.argv)>1 else fetch('https://github.com/onlyPureYogurt')
        pins=public_pins(page)
    Path('pins.json').write_text(json.dumps(pins,indent=2,ensure_ascii=False))
if __name__=='__main__':
    os.chdir(Path(__file__).resolve().parent)
    sync()
