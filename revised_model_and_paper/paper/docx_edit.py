"""
Small helper to edit a Word file in place (no external library): replace
text inside paragraphs while keeping the run formatting, set table cells, add
paragraphs and table rows, and replace embedded pictures.
"""
import html
import re
import zipfile

P_RE = re.compile(r'<w:p[ >].*?</w:p>', re.S)
T_RE = re.compile(r'(<w:t(?: [^>]*)?>)([^<]*)(</w:t>)')
ROW_RE = re.compile(r'<w:tr[ >].*?</w:tr>', re.S)
CELL_RE = re.compile(r'<w:tc>.*?</w:tc>', re.S)


def text_of(xml):
    return html.unescape(''.join(m.group(2) for m in T_RE.finditer(xml)))


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


class Doc:
    def __init__(self, path):
        self.zin = zipfile.ZipFile(path)
        self.files = {n: self.zin.read(n) for n in self.zin.namelist()}
        self.xml = self.files['word/document.xml'].decode('utf8')
        self.log = []

    # ------------------------------------------------------------ paragraphs
    def find_par(self, start, nth=0):
        """(start, end) of the nth paragraph whose text begins with `start`"""
        hits = [m for m in P_RE.finditer(self.xml) if text_of(m.group(0)).startswith(start)]
        assert len(hits) > nth, 'paragraph not found: %r' % start
        return hits[nth].span()

    def replace(self, start, old, new, nth=0, count=1):
        """in the paragraph beginning with `start`, replace `old` by `new` (old must occur `count` times)"""
        for _ in range(count):
            a, b = self.find_par(start, nth)
            p = self.xml[a:b]
            runs = list(T_RE.finditer(p))
            texts = [html.unescape(m.group(2)) for m in runs]
            full = ''.join(texts)
            n = full.count(old)
            assert n >= 1, '%r not in paragraph %r' % (old, start[:40])
            assert count > 1 or n == 1, '%r occurs %d times in paragraph %r' % (old, n, start[:40])
            i0 = full.index(old)
            i1 = i0 + len(old)
            pos, out, done = 0, [], False
            for t in texts:
                s, e = pos, pos + len(t)
                if e <= i0 or s >= i1:
                    out.append(t)
                else:
                    keep_l = t[:max(i0 - s, 0)]
                    keep_r = t[max(i1 - s, 0):] if e > i1 else ''
                    out.append(keep_l + ('' if done else new) + keep_r)
                    done = True
                pos = e
            # rebuild from the end so that the spans stay valid
            for m, t in reversed(list(zip(runs, out))):
                tag = m.group(1)
                if (t[:1] == ' ' or t[-1:] == ' ') and 'xml:space' not in tag:
                    tag = tag[:-1] + ' xml:space="preserve">'
                p = p[:m.start()] + tag + esc(t) + m.group(3) + p[m.end():]
            self.xml = self.xml[:a] + p + self.xml[b:]
        self.log.append(('replace', start[:30], old, new))

    def set_par(self, start, new, nth=0):
        """replace the whole text of a paragraph (formatting of its first text run)"""
        a, b = self.find_par(start, nth)
        p = self.xml[a:b]
        runs = list(re.finditer(r'<w:r[ >].*?</w:r>', p, re.S))
        first = next(r for r in runs if T_RE.search(r.group(0)))
        keep = T_RE.sub(lambda m: '<w:t xml:space="preserve">' + esc(new) + '</w:t>', first.group(0), count=1)
        keep = re.sub(r'(</w:t>).*?(</w:r>)', r'\1\2', keep, flags=re.S)
        head = p[:runs[0].start()]
        self.xml = self.xml[:a] + head + keep + '</w:p>' + self.xml[b:]

    def insert_after(self, start, new, like=None, nth=0):
        """new paragraph with the text `new` after the paragraph beginning with `start`,
        formatted as the paragraph beginning with `like` (default: the same paragraph)"""
        a, b = self.find_par(start, nth)
        la, lb = self.find_par(like) if like else (a, b)
        p = self.xml[la:lb]
        ppr = re.search(r'<w:pPr>.*?</w:pPr>', p, re.S)
        rpr = re.search(r'<w:r[ >](?:(?!</w:r>).)*?<w:t', p, re.S)
        rp = re.search(r'<w:rPr>.*?</w:rPr>', rpr.group(0), re.S) if rpr else None
        newp = '<w:p>%s<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r></w:p>' % (
            ppr.group(0) if ppr else '', rp.group(0) if rp else '', esc(new))
        self.xml = self.xml[:b] + newp + self.xml[b:]

    def delete_par(self, start, nth=0):
        a, b = self.find_par(start, nth)
        self.xml = self.xml[:a] + self.xml[b:]

    # ------------------------------------------------------------ tables
    def table_span(self, caption):
        """(start, end) of the table that follows the caption paragraph beginning with `caption`"""
        _, b = self.find_par(caption)
        a = self.xml.index('<w:tbl>', b)
        return a, self.xml.index('</w:tbl>', a) + len('</w:tbl>')

    def rows(self, caption):
        a, b = self.table_span(caption)
        return [[text_of(c).strip() for c in CELL_RE.findall(r)] for r in ROW_RE.findall(self.xml[a:b])]

    def _set_cell_xml(self, cell, new):
        ts = list(T_RE.finditer(cell))
        if not ts:                                    # empty cell: add a run to its first paragraph
            return re.sub(r'</w:p>', '<w:r><w:t xml:space="preserve">%s</w:t></w:r></w:p>' % esc(new), cell, count=1)
        for k, m in reversed(list(enumerate(ts))):
            cell = cell[:m.start()] + '<w:t xml:space="preserve">' + (esc(new) if k == 0 else '') + m.group(3) + cell[m.end():]
        return cell

    def set_cell(self, caption, row, col, new):
        a, b = self.table_span(caption)
        t = self.xml[a:b]
        r = list(ROW_RE.finditer(t))[row]
        c = list(CELL_RE.finditer(r.group(0)))[col]
        cell = self._set_cell_xml(c.group(0), new)
        rx = r.group(0)[:c.start()] + cell + r.group(0)[c.end():]
        self.xml = self.xml[:a] + t[:r.start()] + rx + t[r.end():] + self.xml[b:]

    def set_rows(self, caption, values, first_row=1, first_col=0):
        """write a block of cell values (list of rows); None leaves a cell unchanged"""
        for i, row in enumerate(values):
            for j, v in enumerate(row):
                if v is not None:
                    self.set_cell(caption, first_row + i, first_col + j, str(v))

    def add_row(self, caption, after_row, values):
        """copy row `after_row` below itself and fill it with `values`"""
        a, b = self.table_span(caption)
        t = self.xml[a:b]
        r = list(ROW_RE.finditer(t))[after_row]
        self.xml = self.xml[:a] + t[:r.end()] + r.group(0) + t[r.end():] + self.xml[b:]
        self.set_rows(caption, [values], first_row=after_row + 1)

    # ------------------------------------------------------------ pictures
    def pictures(self):
        """media file of each embedded picture, in document order"""
        rels = dict(re.findall(r'<Relationship Id="([^"]+)"[^>]*Target="(media/[^"]+)"',
                               self.files['word/_rels/document.xml.rels'].decode('utf8')))
        rels.update({k: v for v, k in re.findall(r'<Relationship [^>]*Target="(media/[^"]+)"[^>]*Id="([^"]+)"',
                                                 self.files['word/_rels/document.xml.rels'].decode('utf8'))})
        return [rels[i] for i in re.findall(r'<a:blip r:embed="([^"]+)"', self.xml)]

    def set_picture(self, number, png_path):
        """replace the picture number (1 = first) by a PNG file, keeping its width"""
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        media = self.pictures()[number - 1]
        self.files['word/' + media] = open(png_path, 'rb').read()
        w, h = Image.open(png_path).size
        m = list(re.finditer(r'<w:drawing>.*?</w:drawing>', self.xml, re.S))[number - 1]
        d = m.group(0)
        cx = int(re.search(r'<wp:extent cx="(\d+)"', d).group(1))
        cy = int(round(cx * h / w))
        max_cy = 7000000                              # keep the picture on one page
        if cy > max_cy:
            cx, cy = int(round(cx * max_cy / cy)), max_cy
        d = re.sub(r'<wp:extent cx="\d+" cy="\d+"', '<wp:extent cx="%d" cy="%d"' % (cx, cy), d)
        d = re.sub(r'<a:ext cx="\d+" cy="\d+"', '<a:ext cx="%d" cy="%d"' % (cx, cy), d)
        self.xml = self.xml[:m.start()] + d + self.xml[m.end():]

    # ------------------------------------------------------------ output
    def check_gone(self, *snippets):
        body = text_of(self.xml)
        left = [s for s in snippets if s in body]
        assert not left, 'still in the text: %s' % left

    def save(self, path):
        self.files['word/document.xml'] = self.xml.encode('utf8')
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
            for n, data in self.files.items():
                z.writestr(self.zin.getinfo(n), data)
