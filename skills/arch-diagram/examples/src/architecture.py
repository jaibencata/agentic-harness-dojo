"""Architecture: a content site in production. Adapted from drawio-design's port of
diagram-design assets/example-architecture.html: wider gaps for sentence-case arrow labels,
spelled-out type tags, and no ghost numerals."""
import sys
from pathlib import Path
SCRIPTS = Path(__file__).resolve().parents[2] / 'scripts'  # in a copy outside the skill: '<skill>/scripts'
sys.path.insert(0, str(SCRIPTS))
from ddio import Diagram


def build(skin='light'):
    slug = 'architecture' + ('-dark' if skin == 'dark' else '')
    d = Diagram(slug, 1000, 480, skin=skin, page_name='Architecture: content site in production')
    d.title('Content site in production', eyebrow='Architecture · production')
    d.zone('content', 796, 128, 164, 272)
    d.text(852, 132, 52, 12, 'Content', role='eyebrow', color='soft', align='center', upper=True, mask=True)
    reader = d.node('reader', 40, 240, 128, 64, 'Reader', sub='Browser', kind='input', tag='USER')
    cf = d.node('cloudflare', 304, 240, 144, 64, 'Cloudflare', sub='Pages · cache', kind='external', tag='CDN')
    astro = d.node('astro', 584, 240, 160, 64, 'Astro origin', sub='SSR + MDX', kind='focal', tag='ORIGIN')
    mdx = d.node('mdx', 808, 160, 144, 64, 'MDX bundle', sub='src/content/*.mdx', kind='backend', tag='BUNDLE')
    cms = d.node('cms', 808, 320, 144, 64, 'Content CMS', sub='assets · og images', kind='store', tag='CMS')
    d.edge(reader, cf, 'Requests (HTTPS)', kind='link', exit=(1, 0.5), entry=(0, 0.5), label_offset=(0, -12))
    d.edge(cf, astro, 'Renders on cache miss', kind='accent', width=1.4, label_offset=(0, -12))
    d.edge(astro, mdx, 'Reads MDX', exit=(1, 0.3125), entry=(0.5, 1), points=[(880, 260)], label_pos=-0.65,
           label_offset=(0, -12))
    d.edge(astro, cms, 'Queries assets', exit=(1, 0.6875), entry=(0.5, 0), points=[(880, 284)], label_pos=-0.65,
           label_offset=(0, 12))
    d.edge(cf, reader, 'Returns pages', dashed='4 3', exit=(0, 0.75), entry=(1, 0.75), width=1, label_offset=(0, 12))
    d.legend([('focal', 'Origin'), ('backend', 'Bundle'), ('store', 'Store'),
              ('external', 'Cloud service'), ('input', 'User'), ('arrow-link', 'HTTP request'),
              ('arrow-accent', 'Primary flow'), ('arrow-dashed', 'Return')], y=432)
    return d


if __name__ == '__main__':
    from _common import run  # writes ../example-<slug>.drawio; a copy saves its own: build().save('<path>.drawio')
    run(build)
