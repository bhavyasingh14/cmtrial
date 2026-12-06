from pathlib import Path
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from html import escape
from urllib.parse import urljoin
import json
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '_site'
ORIGIN = 'https://cinemandali.org'
TODAY = datetime.now(ZoneInfo('Asia/Kolkata')).date()

home = (ROOT / 'index.html').read_text(encoding='utf-8')

data = json.loads(
    (ROOT / 'puzzles.json').read_text(encoding='utf-8')
)


def root_links(text):
    def replace(match):
        value = match[3]

        if (
            value
            and not value.startswith(('/', '#'))
            and not re.match(r'^[a-zA-Z][\w+.-]*:', value)
        ):
            value = urljoin('/', value)

        return match[1] + match[2] + value + match[2]

    return re.sub(
        r'(\b(?:href|src|poster)\s*=\s*)(["\'])(.*?)\2',
        replace,
        text
    )


def write(path, text):
    target = OUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding='utf-8')


def label(day):
    return day.strftime('%d %B %Y').lstrip('0')


app_source = (ROOT / 'app.js').read_text(encoding='utf-8')

prefix_match = re.search(
    r'\bconst\s+PREFIX\s*=\s*(["\'])(.*?)\1',
    app_source
)

if not prefix_match:
    raise ValueError('Cannot find the existing PREFIX in app.js.')

prefix = prefix_match[2]

rules_match = re.search(
    r'<dialog\b(?=[^>]*\bid=["\']rulesDialog["\'])'
    r'[^>]*>(.*?)</dialog>',
    home,
    re.S
)

if not rules_match:
    raise ValueError('Cannot find rulesDialog in index.html.')


# Assign dates using the same dated/undated structure as the game.
entries = {}
undated = [p for p in data['puzzles'] if not p.get('date')]

if undated:
    start = date.fromisoformat(data['startDate'])

    entries.update({
        start + timedelta(days=i): puzzle
        for i, puzzle in enumerate(undated)
    })

explicit = set()

for puzzle in data['puzzles']:
    if puzzle.get('date'):
        day = date.fromisoformat(puzzle['date'])

        if day in explicit:
            raise ValueError('Duplicate puzzle date: ' + str(day))

        explicit.add(day)
        entries[day] = puzzle

published = sorted(
    (
        (day, puzzle)
        for day, puzzle in entries.items()
        if day <= TODAY
    ),
    reverse=True
)


# Build a fresh publication directory.
if OUT.exists():
    shutil.rmtree(OUT)

OUT.mkdir()

public_files = [
    'index.html',
    'styles.css',
    'fonts.css',
    'app.js',
    'core.js',
    'content.js',
    'site.js',
    'site.css',
    'puzzles.json',
    'backgrounds.json',
    'assets',
    'photos',
    'fonts',
    'CNAME',
    '_headers',
    'editor.html',
    'editor.css',
    'editor.js',
    'zip.js',
    'guide.html'
]

for name in public_files:
    source = ROOT / name

    if source.is_dir():
        shutil.copytree(source, OUT / name)
    elif source.is_file():
        shutil.copy2(source, OUT / name)


nav = '''
<a href="/">Play today</a>
<a href="/archive/">Archive</a>
<a href="/how-to-play/">How to play</a>
<a href="/about/">About</a>
'''

footer = '''
<footer class="page-footer">
<span class="footer-credit">
  Curated by Bhavya and Kostuv
</span>
  <nav class="site-links" aria-label="Footer">
    <a href="/about/">About &amp; contact</a>
    <a href="/privacy/">Privacy</a>
    <a
      href="https://www.instagram.com/play_cinemandali/"
      target="_blank"
      rel="noopener noreferrer"
    >Instagram</a>
  </nav>
</footer>
'''

analytics = '''
<script
  async
  src="https://www.googletagmanager.com/gtag/js?id=G-KF1X0GDH5X"
></script>
<script>
  window.dataLayer = window.dataLayer || [];

  function gtag() {
    dataLayer.push(arguments);
  }

  gtag('js', new Date());
  gtag('config', 'G-KF1X0GDH5X');
</script>
'''


def page(path, title, description, body):
    document = f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta
    name="viewport"
    content="width=device-width, initial-scale=1"
  >
  <meta name="theme-color" content="#f7f5ed">

  <title>{escape(title)} | CineMandali</title>

  <meta
    name="description"
    content="{escape(description)}"
  >

  <link rel="canonical" href="{ORIGIN}{path}">
  <link
    rel="icon"
    href="/assets/favicon.svg"
    type="image/svg+xml"
  >

  <link rel="stylesheet" href="/fonts.css">
  <link rel="stylesheet" href="/styles.css">
  <link rel="stylesheet" href="/site.css?v=pages-2">

  {analytics}
</head>
<body class="info-body">
  <a class="skip-link" href="#content">Skip to content</a>

  <header class="masthead">
    <a class="info-brand" href="/">
      Cine<em>Mandali</em>
    </a>

    <nav aria-label="Site navigation">
      {nav}
    </nav>
  </header>

  <main id="content" class="info-page">
    <h1>{escape(title)}</h1>
    {body}
  </main>

  {footer}

  <script type="module" src="/site.js"></script>
</body>
</html>
'''

    write(path.strip('/') + '/index.html', document)


# Archive with real, crawlable puzzle links.
months = sorted(
    {day.strftime('%Y-%m') for day, _ in published},
    reverse=True
)

options = ''.join(
    f'<option value="{month}">'
    f'{datetime.strptime(month, "%Y-%m").strftime("%B %Y")}'
    '</option>'
    for month in months
)

cards = ''.join(
    f'<a class="archive-card" data-date="{day}" '
    f'href="/puzzles/{day}/">'
    f'<strong>{escape(label(day))}</strong>'
    '<span class="archive-status">Play this show →</span>'
    '</a>'
    for day, _ in published
)

page(
    '/archive/',
    'The puzzle archive',
    'Play previous CineMandali Bollywood connections puzzles.',
    '<p>Missed a show? Catch up here.</p>'
    '<label for="archiveMonth">Choose a month</label> '
    '<select id="archiveMonth">'
    f'<option value="">All months</option>{options}'
    '</select>'
    '<p id="archiveProgressNote">'
    'Progress is saved on this browser and device.'
    '</p>'
    f'<p id="archiveCount" role="status">{len(published)} shows</p>'
    '<div id="publishedArchive" class="archive-grid" '
    f'data-storage-prefix="{escape(prefix)}">'
    f'{cards}</div>'
)


# Reuse the instructions already present in index.html.
page(
    '/how-to-play/',
    'How to play CineMandali',
    'Learn how to find four hidden connections in sixteen cards.',
    '<div class="rules-page">'
    + root_links(rules_match[1])
    + '</div><p><a href="/">Play today’s puzzle →</a></p>'
)

page(
    '/about/',
    'About CineMandali',
    'Meet the daily Bollywood connections game and send your suggestions.',
    '<p>CineMandali is an independent daily Bollywood connections game.</p>'
    '<p class="curator-credit">Curated by '
    '<strong>Bhavya and Kostuv</strong>.</p>'
    '<p>Find four groups of four cards. A fresh puzzle arrives '
    'at midnight, India time.</p>'
    '<h2>Have a connection in mind?</h2>'
    '<p>Send suggestions, corrections or puzzle ideas to '
    '<a href="mailto:hello@cinemandali.org">'
    'hello@cinemandali.org</a>.</p>'
)

page(
    '/privacy/',
    'Privacy',
    'How CineMandali uses browser storage and analytics.',
    '<h2>Progress on your device</h2>'
    '<p>Your guesses, results and statistics are saved in this '
    'browser using local storage. Clearing browser storage can '
    'remove them. They do not automatically sync between devices.</p>'
    '<h2>Analytics</h2>'
    '<p>CineMandali uses Google Analytics to measure visits and '
    'game interactions, including puzzle starts, completions, '
    'result copies and community-link clicks. Google Analytics '
    'may use cookies depending on the site’s configuration.</p>'
    '<h2>External links</h2>'
    '<p>WhatsApp and Instagram have their own privacy policies. '
    'Clicking a community link does not automatically join '
    'the community.</p>'
    '<h2>Contact</h2>'
    '<p>Questions: <a href="mailto:hello@cinemandali.org">'
    'hello@cinemandali.org</a>.</p>'
)


# Each dated page uses the existing game HTML.
urls = [
    '/',
    '/archive/',
    '/how-to-play/',
    '/about/',
    '/privacy/'
]

for day, puzzle in sorted(entries.items()):
    path = f'/puzzles/{day}/'
    text = root_links(home)

    title = (
        f'CineMandali — {label(day)} '
        'Bollywood connections puzzle'
    )

    text = re.sub(
        r'<title>.*?</title>',
        '<title>' + escape(title) + '</title>',
        text,
        flags=re.S
    )

    # Replace the homepage canonical and description.
    text = re.sub(
        r'<link\b(?=[^>]*\brel=["\']canonical["\'])[^>]*>',
        '',
        text,
        flags=re.I
    )

    text = re.sub(
        r'<meta\b(?=[^>]*\bname=["\']description["\'])[^>]*>',
        '',
        text,
        flags=re.I
    )

    metadata = (
        f'<link rel="canonical" href="{ORIGIN}{path}">'
        '<meta name="description" content="'
        'Play CineMandali’s Bollywood connections puzzle for '
        f'{escape(label(day))}. Find four groups of four cards.">'
    )

    # Pre-create scheduled pages, but keep them out of search
    # until a build runs after their release date.
    if day > TODAY:
        metadata += '<meta name="robots" content="noindex">'

    text = text.replace('</head>', metadata + '</head>', 1)

    titles = sorted(
        item if isinstance(item, str) else item['title']
        for group in puzzle['groups']
        for item in group['items']
    )

    items = ''.join(
        '<li>' + escape(title) + '</li>'
        for title in titles
    )

    context = (
        '<section class="puzzle-context">'
        f'<h2>The {escape(label(day))} puzzle</h2>'
        '<p>Find four hidden connections among sixteen cards. '
        '<a href="/how-to-play/">Read the rules</a> or '
        '<a href="/archive/">browse the archive</a>.</p>'
        '<details>'
        '<summary>View this puzzle’s card list</summary>'
        f'<ul>{items}</ul>'
        '</details>'
        '</section>'
    )

    if day <= TODAY:
        text = text.replace(
            '</main>',
            context + '</main>',
            1
        )

    write(path.strip('/') + '/index.html', text)

    if day <= TODAY:
        urls.append(path)


# Sitemap and robots.txt.
write(
    'sitemap.xml',
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    + ''.join(
        '<url><loc>'
        + escape(ORIGIN + path)
        + '</loc></url>'
        for path in urls
    )
    + '</urlset>'
)

robots_path = ROOT / 'robots.txt'

robots = (
    robots_path.read_text(encoding='utf-8')
    if robots_path.exists()
    else 'User-agent: *\nAllow: /\n'
)

if ORIGIN + '/sitemap.xml' not in robots:
    robots += '\nSitemap: ' + ORIGIN + '/sitemap.xml\n'

write('robots.txt', robots)
write('.nojekyll', '')

print(
    f'Built {len(entries)} puzzle pages '
    f'({len(published)} released) '
    'and 4 information pages in _site/.'
)
