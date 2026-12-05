from pathlib import Path
import re

OUT = Path(__file__).resolve().parents[1] / '_site'
BASE = '/cmtrial/'
DEMO_URL = 'https://bhavyasingh14.github.io/cmtrial/'

if not (OUT / 'index.html').is_file():
    raise SystemExit(
        'Run build_pages.py before prepare_demo.py.'
    )


def rewrite_attribute(match):
    value = match[3]

    if value.startswith('https://cinemandali.org/'):
        value = (
            DEMO_URL
            + value[len('https://cinemandali.org/'):]
        )

    elif (
        value.startswith('/')
        and not value.startswith('//')
        and not value.startswith(BASE)
    ):
        value = BASE + value.lstrip('/')

    return match[1] + match[2] + value + match[2]


def remove_analytics(match):
    script = match[0]

    if (
        'googletagmanager.com/gtag/' in script
        or re.search(
            r"""gtag\s*\(\s*['"]config['"]""",
            script
        )
    ):
        return ''

    return script


# Correct links and assets on every generated HTML page.
for path in OUT.rglob('*.html'):
    text = path.read_text(encoding='utf-8')

    text = re.sub(
        r"""(\b(?:href|src|poster)\s*=\s*)(["'])(.*?)\2""",
        rewrite_attribute,
        text
    )

    # Keep demo visits out of your production analytics.
    text = re.sub(
        r'<script\b[^>]*>.*?</script>',
        remove_analytics,
        text,
        flags=re.S | re.I
    )

    # Keep the demo out of search results.
    text = re.sub(
        r"""<meta\b(?=[^>]*\bname=["']robots["'])[^>]*>""",
        '',
        text,
        flags=re.I
    )

    text = text.replace(
        '</head>',
        '<meta name="robots" content="noindex, nofollow">'
        '</head>',
        1
    )

    path.write_text(text, encoding='utf-8')


# Correct runtime data requests, images and shared links.
for name in ['app.js', 'site.js']:
    path = OUT / name
    text = path.read_text(encoding='utf-8')

    for quote in ["'", '"', '`']:
        for value in [
            '/',
            '/puzzles.json',
            '/backgrounds.json',
            '/puzzles/${roundDate}/'
        ]:
            text = text.replace(
                quote + value + quote,
                quote + BASE + value.lstrip('/') + quote
            )

    # Allow dated puzzle addresses beneath /cmtrial/.
    text = text.replace(
        r'^\/puzzles\/',
        r'\/puzzles\/'
    )

    path.write_text(text, encoding='utf-8')


# Exclude the production custom-domain declaration.
(OUT / 'CNAME').unlink(missing_ok=True)

print('Prepared the cmtrial demo.')
