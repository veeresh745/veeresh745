"""Generate a self-hosted activity card. Run from the profile repository root."""
from datetime import datetime,timezone,timedelta
from pathlib import Path
from collections import Counter
from urllib.request import Request,urlopen
from html import escape
import os,json
from hashlib import sha256
USER='veeresh745'
def api(path,body=None):
    req=Request('https://api.github.com/'+path,headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json','Content-Type':'application/json','User-Agent':'profile-activity'},data=json.dumps(body).encode() if body else None)
    with urlopen(req,timeout=35) as response:
        return json.load(response)
def pages(path,limit):
    for i in range(1,limit+1):
        batch=api(path+('&' if '?' in path else '?')+f'per_page=100&page={i}')
        yield from batch
        if len(batch)<100:break
def collect():
    now=datetime.now(timezone.utc)
    data=api('graphql',{'query':'query {user(login:"veeresh745"){contributionsCollection {totalCommitContributions totalPullRequestContributions}}}'})
    if data.get('errors'):raise ValueError(data['errors'])
    c=data['data']['user']['contributionsCollection']
    events=list(pages(f'users/{USER}/events/public',3))
    pushes=sum(e['type']=='PushEvent' and datetime.fromisoformat(e['created_at'].replace('Z','+00:00'))>=now-timedelta(days=30) for e in events)
    langs=Counter()
    for repo in pages(f'users/{USER}/repos?type=owner',100):
        if not repo['fork'] and not repo['private'] and repo['name'].lower()!=USER:
            langs.update(api('repos/'+repo['full_name']+'/languages'))
    return [c['totalCommitContributions'],c['totalPullRequestContributions'],pushes],langs,now.strftime('%d %b %Y')
def render(values,langs,date):
    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 390" width="1200" height="390"><rect width="1200" height="390" rx="15" fill="#060708"/>']
    def label(x,y,s,size=21,c='#e9ebed',anchor='start'):
        out.append(f'<text x="{x}" y="{y}" fill="{c}" text-anchor="{anchor}" font-family="DejaVu Sans, sans-serif" font-size="{size}">{escape(str(s))}</text>')
    def rect(x,y,w,h,c,r=0):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>')
    accent='#99dbce'
    label(36,46,'PUBLIC ACTIVITY',21,accent)
    label(1164,46,date,20,'#acb4bc','end')
    for i,(n,k) in enumerate(zip(values,['Commits · 12 months','PRs opened · 12 months','Pushes · 30 days*'])):
        label(200+i*400,117,n,48,'#f6f7f8','middle')
        label(200+i*400,153,k,20,'#b6bfc6','middle')
        if i:rect(i*400,79,1,78,'#333638')
    label(36,199,'Most used languages',26)
    label(1164,199,'Public code by bytes',20,'#b6bfc6','end')
    colors=[accent,'#ebedf0','#98a1ae','#64727b','#48545b','#373d43']
    total=sum(langs.values())
    items=langs.most_common(5) if total else []
    if total and len(langs)>5:items.append(('Other',total-sum(n for _,n in items)))
    x=36
    for i,(name,n) in enumerate(items):
        p = n / total
        w = 1128 * p
        rect(x,226,w,12,colors[i]);x+=w
        xx=36+380*(i%3);yy=290+51*(i//3)
        rect(xx,yy-14,13,13,colors[i],3)
        label(xx+24,yy,name[:20],20)
        label(xx+343,yy,f'{p:.1%}',20,'#c0c7ce','end')
    if not total:label(36,294,'No public language data available')
    return ''.join(out)+'</svg>'
def section(tag,body):
    p=Path('README.md');s=p.read_text();a=f'<!-- {tag}:START -->';b=f'<!-- {tag}:END -->'
    assert s.count(a)==s.count(b)==1
    p.write_text(s.split(a)[0]+a+'\n'+body+'\n'+b+s.split(b)[1])
def streak_counts(today,days):
    # Use calendar dates so missing dates break a run. Today can still be in progress.
    active=sorted(datetime.fromisoformat(k).date() for k,n in days.items() if n>0 and k<=today.isoformat())
    prev=None
    best=run=0
    for day in active:
        run=run+1 if prev and day-prev==timedelta(days=1) else 1
        best=max(best,run)
        prev=day
    current=run if prev and (today-prev).days<=1 else 0
    return [sum(n for k,n in days.items() if k<=today.isoformat()),current,best]
def lifetime(now):
    first=api('users/'+USER)['created_at'][:10]
    start=datetime.fromisoformat(first+'T00:00:00+00:00')
    days={}
    while start<=now:
        end=min(now,start+timedelta(days=359,hours=23,minutes=59,seconds=59))
        query='query($start:DateTime!,$end:DateTime!){user(login:"veeresh745"){contributionsCollection(from:$start,to:$end){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}'
        data=api('graphql',{'query':query,'variables':{'start':start.strftime('%Y-%m-%dT%H:%M:%SZ'),'end':end.strftime('%Y-%m-%dT%H:%M:%SZ')}})
        if data.get('errors'):raise ValueError(data['errors'])
        for week in data['data']['user']['contributionsCollection']['contributionCalendar']['weeks']:
            for day in week['contributionDays']:
                key=day['date']
                if start.date().isoformat()<=key<=end.date().isoformat():
                    days[key]=day['contributionCount']
        start=end+timedelta(seconds=1)
    return streak_counts(now.date(),days)
def streak_card(numbers,stamp):
    icons=['<path d="M2 6l10-5 10 5-10 5z M2 12l10 5 10-5M2 18l10 5 10-5"/>',
           '<path d="M13 1c2 8-6 7-3 13 3-1 5-3 6-7 11 12-2 19-9 14C0 16 7 9 7 9c0 4 2 4 2 4-2-5 5-7 4-12z"/>',
           '<path d="M5 2h14v5c0 11-14 11-14 0z M5 4H1q0 7 6 7M19 4h4q0 7-6 7 M12 15v6M7 22h10"/>']
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="264" viewBox="0 0 1200 264" font-family="DejaVu Sans,sans-serif" text-anchor="middle"><rect width="1200" height="264" rx="15" fill="#060708"/>']
    for i,(val,title) in enumerate(zip(numbers,['Total contributions','Current streak','Longest streak'])):
        x=200+400*i
        if i:out.append(f'<path d="M{x-200} 38v152" stroke="#30373a" stroke-width="2"/>')
        out.append(f'<g transform="translate({x-21},27) scale(1.75)" fill="none" stroke="#99dbce" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round">{icons[i]}</g>')
        desc=f'{val:,}' if not i else f'{val:,} day'+('s' if val!=1 else '')
        out.append(f'<text x="{x}" y="132" font-size="49" font-weight="bold" fill="#f0f4f6">{desc}</text><text x="{x}" y="177" font-size="25" fill="#c1c8d1">{title}</text>')
    out.append(f'<text x="600" y="233" font-size="18" fill="#99dbce">PUBLIC CALENDAR   ·   ALL TIME   ·   {escape(stamp)}</text></svg>')
    return ''.join(out)
def publish(values,langs,date,stats):
    streaks = streak_card(stats, date)
    activity = render(values, langs, date)
    # Keep the standalone streak file for the existing workflow.
    Path('assets/streaks.svg').write_text(streaks)
    top = streaks[streaks.index('<g '):streaks.rindex('<text x="600" y="233"')]
    bottom = activity[activity.index('<text x="36" y="46"'):].removesuffix('</svg>')
    card = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="585" viewBox="0 0 1200 585">'
        '<rect width="1200" height="585" rx="15" fill="#060708"/>'
        '<g font-family="DejaVu Sans,sans-serif" text-anchor="middle">' + top + '</g>'
        '<path d="M36 208H1164" stroke="#30373a" stroke-width="2"/>'
        '<g transform="translate(0 205)">' + bottom + '</g></svg>'
    ).replace('Total contributions', 'All-time contributions').replace('Pushes · 30 days*', 'Recent pushes · 30 days')
    Path('assets/activity.svg').write_text(card)
    version = sha256(card.encode()).hexdigest()[:12]
    src = f'https://raw.githubusercontent.com/{USER}/{USER}/main/assets/activity.svg?v={version}'
    section('METRICS', f'<img src="{src}" width="100%" alt="Public contributions, current and longest streaks, commits, pull requests, pushes and most used languages">')
    readme = Path('README.md')
    readme.write_text(readme.read_text().replace('[Contributions](#github-activity)', '[GitHub stats](#github-stats)'))
    print('Published single stats card', version)
if __name__=='__main__':
    publish(*collect(), lifetime(datetime.now(timezone.utc)))
