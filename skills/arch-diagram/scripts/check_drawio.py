#!/usr/bin/env python3
"""check_drawio.py - the technical checks for a .drawio file, before anyone looks at it.

Usage: python3 check_drawio.py <file.drawio> [--style PATH] [--no-export] [--strict]

Works on any .drawio (generated or edited by hand), every page of it. Checks (rubric rule in brackets):
  page        the page has a name that is not draw.io's default 'Page-1' or ddio's default (the slug) (R1)
  date        some text carries a YYYY-MM-DD date, such as the 'UPDATED' stamp (R14)
  grid        vertex x, y, width, height are multiples of 4 (top-level cells; text cells, child cells and
              data marks made with mark=True (style ddMark=1) are exempt)
  bounds      every top-level vertex sits inside the page (pageWidth x pageHeight)
  text        html=0, no auto-wrap (whiteSpace=wrap exports as an image), and each line fits its box
              by the width budget (0.60em sans, 0.62em mono, wide characters 1em)
  fonts       every labelled cell names a family of the style file (none means Helvetica), no web-font
              link, no vertical text (R12)
  flat        no shadow (cell or page), glass, sketch, gradient, rotation or flow animation (R11)
  palette     every colour is a role colour of the style file (either polarity), or white/none
  edges       connectors are orthogonal (edgeStyle=orthogonalEdgeStyle) unless curved=1 or a plain line;
              explicit waypoints share x or y with their neighbours (no diagonals between waypoints) (R9);
              a connector attached at one end only fails (R5)
  labels      warns on a connector between two boxes with no label, or with arrowheads at both ends; ER
              cardinality ends are not arrowheads (R5)
  ports       two edges never share the same attach point on the same box (R9)
  focal       warns when the accent marks more than 2 elements: box outlines plus connectors, free sequence
              messages included; legend samples, tags, step badges and marks excluded (R8)
  budget      warns above 9 primary nodes or 12 connectors (R3; types may allow more, see layout-budget.md)
  overlap     sibling boxes (not zones) do not overlap
  export      draw.io exports to SVG with no <image> and no <foreignObject> (needs the drawio CLI)

Exit code 0 when no FAIL. Fix or explain every WARN.

Adapted from drawio-design's checker (Mitchell Stares, MIT): the page, date, fonts, flat, labels and
one-end checks, and accent connectors in the focal count, are new.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ddio import STYLE, Skin, text_width  # noqa: E402

COLOR_KEYS = ('fillColor', 'strokeColor', 'fontColor', 'labelBackgroundColor', 'gradientColor')
DECORATION = (('shadow', '1'), ('glass', '1'), ('sketch', '1'), ('flowAnimation', '1'))
DATE_RE = re.compile(r'\b\d{4}-\d{2}-\d{2}\b')


def parse_style(s: str) -> dict:
    out = {}
    for part in (s or '').split(';'):
        if not part:
            continue
        if '=' in part:
            k, v = part.split('=', 1)
            out[k] = v
        else:
            out[part] = None
    return out


def load_pages(path: Path) -> list:
    """(diagram, model) for every page; a compressed page stops the check."""
    root = ET.parse(path).getroot()
    pages = []
    diagrams = root.findall('diagram') or [None]
    for diagram in diagrams:
        model = diagram.find('mxGraphModel') if diagram is not None else root.find('.//mxGraphModel')
        if model is None:
            raise SystemExit(f'{path}: compressed or unsupported file. Save it uncompressed (File > Properties > Compressed off).')
        pages.append((diagram, model))
    return pages


class Style:
    """What the style file allows: colours (either skin), font families, the accent."""

    def __init__(self, guide: Path):
        self.name = guide.name
        self.allowed = {'#ffffff', 'none', 'default', 'inherit'}
        self.families, self.mono, self.accent = set(), set(), set()
        for pol in ('light', 'dark'):
            try:
                sk = Skin(guide, pol)
            except ValueError:
                continue
            self.allowed |= {h for h, _ in sk.roles.values()}
            self.families |= {sk.font(role) for role in sk.fonts}
            self.mono |= {f.split(',')[0].strip("'\" ") for f in sk.fonts.values() if 'mono' in f.lower()}
            self.accent.add(sk.color('accent')[0])


def is_arrowhead(marker) -> bool:
    """draw.io marker names: 'none' and the ER cardinality ends (ERmany, ERmandOne...) are not arrowheads."""
    return bool(marker) and marker != 'none' and not marker.startswith('ER')


def check_page(diagram, model, style: Style):
    """Return (fails, warns, boxes counted, connectors) for one page."""
    fails, warns = [], []
    W = float(model.get('pageWidth', 0) or 0)
    H = float(model.get('pageHeight', 0) or 0)

    name = (diagram.get('name') or '') if diagram is not None else ''
    page_id = diagram.get('id') if diagram is not None else None
    if not name or re.fullmatch(r'Page-\d+', name) or name == page_id:
        fails.append(f'page      the page is named {name!r}; name it by type and scope, e.g. "Architecture: order platform" '
                     '(Diagram(page_name=...))')
    if model.get('shadow') == '1':
        fails.append('flat      the page has draw.io\'s shadow option on; draw flat')

    cells = {}
    for el in model.find('root'):
        if el.tag in ('object', 'UserObject'):
            # draw.io wraps a cell that carries custom properties: id and label live on the wrapper
            inner = el.find('mxCell')
            if inner is None:
                continue
            inner.set('id', el.get('id'))
            inner.set('value', el.get('label', ''))
            cells[el.get('id')] = inner
        elif el.tag == 'mxCell':
            cells[el.get('id')] = el
    geo = {}
    for cid, c in cells.items():
        g = c.find('mxGeometry')
        if c.get('vertex') == '1' and g is not None:
            geo[cid] = tuple(float(g.get(k, 0) or 0) for k in ('x', 'y', 'width', 'height'))

    def absolute(cid):
        x, y, w, h = geo[cid]
        p = cells[cid].get('parent')
        while p in geo:
            px, py, _, _ = geo[p]
            x, y = x + px, y + py
            p = cells[p].get('parent')
        return x, y, w, h

    focal = 0
    primary = 0
    ports = {}
    boxes = []
    dated = False
    edge_labels = {c.get('parent') for c in cells.values() if c.get('vertex') == '1' and (c.get('value') or '')}
    def key_cell(cid, st) -> bool:
        """A legend sample or other key: marked by the library (ddMark, ddStep), or a local id starting 'legend'."""
        local = cid[len(page_id) + 1:] if page_id and cid.startswith(page_id + '-') else cid
        return 'ddMark' in st or 'ddStep' in st or local.startswith('legend')

    for cid, c in cells.items():
        st = parse_style(c.get('style', ''))
        val = c.get('value', '') or ''
        is_v = c.get('vertex') == '1'
        is_e = c.get('edge') == '1'
        top = c.get('parent') == '1'
        if DATE_RE.search(val):
            dated = True
        for key, bad in DECORATION:
            if st.get(key) == bad:
                fails.append(f'flat      {cid}: {key}={bad}; draw flat')
        if (st.get('gradientColor') or 'none').lower() not in ('none', 'default'):
            fails.append(f'flat      {cid}: gradientColor={st["gradientColor"]}; draw flat')
        if st.get('rotation') not in (None, '', '0'):
            fails.append(f'flat      {cid}: rotation={st["rotation"]}; nothing is rotated')
        if val and (st.get('horizontal') == '0' or (st.get('textDirection') or '').startswith('vertical')):
            fails.append(f'fonts     {cid}: vertical text; keep every label horizontal')
        if 'fontSource' in st:
            fails.append(f'fonts     {cid}: fontSource is a web-font link; use installed fonts only')
        if val and (is_v or is_e) and style.families:
            fam = st.get('fontFamily')
            if not fam:
                fails.append(f'fonts     {cid}: no fontFamily, so draw.io draws Helvetica; '
                             f'use {" or ".join(sorted(style.families))}')
            elif fam not in style.families:
                fails.append(f'fonts     {cid}: fontFamily={fam} is not a family of {style.name} '
                             f'({", ".join(sorted(style.families))})')
        for k in COLOR_KEYS:
            v = st.get(k)
            if v and v.lower() not in style.allowed and not v.lower().startswith('light-dark'):
                fails.append(f'palette   {cid}: {k}={v} is not a colour of {style.name}')
        if st.get('html') == '1' and val:
            warns.append(f'text      {cid}: html=1 label; use html=0 so the label exports as plain SVG text')
        if st.get('whiteSpace') == 'wrap' and val:
            fails.append(f'text      {cid}: whiteSpace=wrap exports as an image; break lines with newlines instead')
        if is_v and cid in geo:
            x, y, w, h = geo[cid]
            if top and 'text' not in st and 'ddMark' not in st:
                for dim, v in zip(('x', 'y', 'width', 'height'), (x, y, w, h)):
                    if v % 4:
                        fails.append(f'grid      {cid}: {dim}={v:g} is not a multiple of 4')
                if W and H and (x < 0 or y < 0 or x + w > W + 0.5 or y + h > H + 0.5):
                    fails.append(f'bounds    {cid}: ({x:g},{y:g},{w:g},{h:g}) is outside the {W:g}x{H:g} page')
            if val:
                size = float(st.get('fontSize') or 12)
                fam = st.get('fontFamily') or ''
                mono = fam in style.mono or 'mono' in fam.lower()
                pad = float(st.get('spacingLeft', 0) or 0) + float(st.get('spacingRight', 0) or 0)
                for ln in val.split('\n'):
                    tw = text_width(ln, size, mono=mono)
                    if tw > w - pad + 0.3 * size:
                        fails.append(f'text      {cid}: "{ln}" needs ~{tw:.0f}px at {size:g}px but the box is {w - pad:g}px')
            fill = (st.get('fillColor') or '').lower()
            stroke = (st.get('strokeColor') or '').lower()
            decor = key_cell(cid, st)
            if 'text' not in st and (stroke in style.accent) and top and not decor:
                focal += 1
            has_label = bool(val) or any(c2.get('parent') == cid and (c2.get('value') or '') for c2 in cells.values())
            if 'text' not in st and top and not st.get('shape', '').startswith('stencil') and fill != 'none' and has_label \
                    and not decor:
                primary += 1
                boxes.append((cid, absolute(cid)))
        if is_e:
            g = c.find('mxGeometry')
            for end in ('source', 'target'):
                if c.get(end) and c.get(end) not in cells:
                    fails.append(f'edges     {cid}: {end}="{c.get(end)}" does not exist (ids are slug-prefixed)')
            if bool(c.get('source')) != bool(c.get('target')):
                fails.append(f'edges     {cid}: attached at one end only; attach both ends so it follows a dragged box')
            routed = bool(c.get('source') or c.get('target')) or 'edgeStyle' in st  # not a plain line() rule
            if routed and (st.get('strokeColor') or '').lower() in style.accent and not key_cell(cid, st):
                focal += 1
            if c.get('source') and c.get('target'):
                if not val and cid not in edge_labels:
                    warns.append(f'labels    {cid}: connector {c.get("source")} -> {c.get("target")} has no label; '
                                 'say what moves ("Sends order events (HTTPS)"), or note why none is needed '
                                 '(a plain next step in a flowchart or swimlane)')
                if is_arrowhead(st.get('startArrow')) and is_arrowhead(st.get('endArrow', 'classic')):
                    warns.append(f'labels    {cid}: arrowheads at both ends; draw request and response as two arrows')
            if 'edgeStyle' not in st and 'curved' not in st and 'ddStraight' not in st and (c.get('source') or c.get('target')):
                fails.append(f'edges     {cid}: connector is not orthogonal (set edgeStyle=orthogonalEdgeStyle)')
            pts = [(float(p.get('x', 0)), float(p.get('y', 0))) for p in g.findall('./Array/mxPoint')] if g is not None else []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                if x1 != x2 and y1 != y2 and 'curved' not in st and 'ddStraight' not in st:
                    fails.append(f'edges     {cid}: waypoints ({x1:g},{y1:g})->({x2:g},{y2:g}) make a diagonal')
            for end, fx, fy in (('source', 'exitX', 'exitY'), ('target', 'entryX', 'entryY')):
                node = c.get(end)
                if node and fx in st:
                    key = (node, st[fx], st[fy])
                    if key in ports:
                        fails.append(f'ports     {cid} and {ports[key]} share the point ({st[fx]},{st[fy]}) on {node}')
                    ports[key] = cid

    n_edges = sum(1 for c in cells.values() if c.get('edge') == '1' and (c.get('source') or c.get('target')))
    if not dated:
        fails.append('date      no YYYY-MM-DD date on the page; ddio stamps "UPDATED <date>" unless updated=False')
    if focal > 2:
        warns.append(f'focal     the accent marks {focal} elements (box outlines and connectors); keep it to 1-2')
    if primary > 9:
        warns.append(f'budget    {primary} labelled boxes (budget 9 for most types; check layout-budget.md)')
    if n_edges > 12:
        warns.append(f'budget    {n_edges} connectors (budget 12 for most types)')
    for i, (c1, (x1, y1, w1, h1)) in enumerate(boxes):
        for c2, (x2, y2, w2, h2) in boxes[i + 1:]:
            if x1 < x2 + w2 and x2 < x1 + w1 and y1 < y2 + h2 and y2 < y1 + h1:
                if cells[c2].get('parent') == c1 or cells[c1].get('parent') == c2:
                    continue
                warns.append(f'overlap   {c1} and {c2} overlap')
    return fails, warns, primary, n_edges


def export_check(path: Path) -> tuple[list, list]:
    """Export every page to SVG and look for labels draw.io had to draw as images or HTML."""
    from export import find_drawio
    exe = find_drawio()
    if not exe:
        return [], ['export    drawio CLI not found; export not checked']
    fails = []
    with tempfile.TemporaryDirectory() as td:
        for n in range(1, len(load_pages(path)) + 1):
            out = Path(td) / f'p{n}.svg'
            subprocess.run([exe, '-x', '-f', 'svg', '-p', str(n), '-o', str(out), str(path)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if not out.exists():
                fails.append(f'export    draw.io did not export page {n}')
                continue
            svg = out.read_text(encoding="utf-8")
            if '<image' in svg:
                fails.append(f'export    page {n}: SVG contains an <image> (usually an auto-wrapped or HTML label)')
            if '<foreignObject' in svg:
                fails.append(f'export    page {n}: SVG contains <foreignObject> (an HTML label); use html=0')
    return fails, []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('file')
    ap.add_argument('--style', help='style file (default: the skill\'s references/style.md)')
    ap.add_argument('--no-export', action='store_true')
    ap.add_argument('--strict', action='store_true', help='treat warnings as failures')
    a = ap.parse_args()
    path = Path(a.file)
    style = Style(Path(a.style) if a.style else STYLE)
    pages = load_pages(path)
    fails, warns, boxes, edges = [], [], 0, 0
    for diagram, model in pages:
        f, w, b, e = check_page(diagram, model, style)
        prefix = f'[{diagram.get("name")}] ' if len(pages) > 1 and diagram is not None else ''
        fails += [prefix + x for x in f]
        warns += [prefix + x for x in w]
        boxes, edges = boxes + b, edges + e
    if not a.no_export:
        f, w = export_check(path)
        fails += f
        warns += w

    for f in fails:
        print('FAIL ' + f)
    for w in warns:
        print('WARN ' + w)
    ok = not fails and not (a.strict and warns)
    print(f'{"OK" if ok else "FAIL"} {path}  ({len(pages)} page{"s" if len(pages) > 1 else ""}, {boxes} boxes, {edges} connectors)')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
