"""Generate a public GitHub activity chart from GitHub's contribution calendar.
No private repository token is required or requested. Fail without overwriting a good chart.
"""
import datetime as dt
import html
import json
import os
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'assets' / 'contribution-activity.svg'
USER = 'Hassaan68'


def get_contributions():
    token = os.environ.get('GH_TOKEN')
    if not token:
        raise RuntimeError('GH_TOKEN is required (the workflow supplies its repository token).')
    query = '''query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar { weeks { contributionDays { date contributionCount } } } } } }'''
    request = urllib.request.Request('https://api.github.com/graphql',
        data=json.dumps({'query': query, 'variables': {'login': USER}}).encode(),
        headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json',
                 'User-Agent': 'profile-contributions-chart'})
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get('errors'):
        raise RuntimeError('GitHub rejected contribution query: ' + str(result['errors']))
    calendar = result['data']['user']['contributionsCollection']['contributionCalendar']
    days = [(dt.date.fromisoformat(day['date']), int(day['contributionCount']))
            for week in calendar['weeks'] for day in week['contributionDays']]
    if not days:
        raise RuntimeError('GitHub returned an empty calendar; preserving existing image.')
    return sorted(days)[-90:]


def render(days):
    if not days or any(n < 0 for _, n in days):
        raise ValueError('Missing or invalid contribution data')
    width, height = 1000, 275
    left, right, top, bottom = 65, 967, 88, 226
    max_value = max(1, max(n for _, n in days))
    step = max(1, (max_value + 3) // 4)
    ceiling = step * 4
    x = lambda i: left + (right-left)*i/max(1,len(days)-1)
    y = lambda n: bottom - (bottom-top)*n/ceiling
    points = [(x(i), y(n)) for i, (_, n) in enumerate(days)]
    line = ' '.join(f'{a:.2f},{b:.2f}' for a,b in points)
    area = f'{left},{bottom} ' + line + f' {points[-1][0]:.2f},{bottom}'
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="GitHub contributions over the last {len(days)} days">',
           '<defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#2dd4bf" stop-opacity=".3"/><stop offset="1" stop-color="#2dd4bf" stop-opacity=".02"/></linearGradient></defs>',
           '<rect width="1000" height="275" rx="16" fill="#101b2c"/>',
           '<g font-family="system-ui, sans-serif">',
           '<text x="30" y="33" fill="#f1f5f9" font-size="22" font-weight="700">GitHub contribution activity</text>',
           f'<text x="30" y="57" fill="#a5b4c8" font-size="13">{len(days)} days  ·  {sum(n for _,n in days):,} contributions  ·  {html.escape(days[0][0].isoformat())} to {html.escape(days[-1][0].isoformat())}</text>']
    for i in range(5):
        n = step*i
        yy = y(n)
        out.append(f'<line x1="{left}" y1="{yy:.2f}" x2="{right}" y2="{yy:.2f}" stroke="#344359" stroke-dasharray="3 4"/>')
        out.append(f'<text x="{left-9}" y="{yy+4:.2f}" text-anchor="end" fill="#9aadc5" font-size="11">{n}</text>')
    out.append(f'<polygon points="{area}" fill="url(#fill)"/>')
    out.append(f'<polyline points="{line}" fill="none" stroke="#5eead4" stroke-width="2.3" stroke-linejoin="round" stroke-linecap="round"/>')
    for i in sorted({round((len(days)-1)*k/5) for k in range(6)}):
        out.append(f'<text x="{x(i):.2f}" y="249" text-anchor="middle" font-size="11" fill="#9aadc5">{days[i][0].strftime("%d %b")}</text>')
    out.append('<text x="30" y="266" fill="#7387a2" font-size="10">Source: GitHub contribution calendar · activity visible to the workflow token</text></g></svg>')
    return '\n'.join(out)+'\n'

if __name__ == '__main__':
    svg = render(get_contributions())
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(svg, encoding='utf-8')
    print('Updated', OUTPUT)
