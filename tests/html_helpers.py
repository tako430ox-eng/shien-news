"""HTMLの要素境界を保ったまま本文・折りたたみの要点を検査する補助。

最初の </div> で切ると、入れ子の箱以降の文を見落とす。既存の内容保持・
期限可視のテストでは、HTMLParserで対応する終了タグを求めて範囲を取る。
ブラウザのアクセシビリティツリーや読み上げを検査するものではない。
"""
from dataclasses import dataclass, field
from html.parser import HTMLParser


VOID = frozenset("area base br col embed hr img input link meta param source track wbr".split())


@dataclass
class Element:
    source: str
    tag: str
    attrs: dict
    start: int
    content_start: int
    content_end: int
    end: int
    children: list = field(default_factory=list)

    @property
    def html(self):
        return self.source[self.start:self.end]

    @property
    def inner(self):
        return self.source[self.content_start:self.content_end]

    def has_class(self, name):
        return name in self.attrs.get("class", "").split()

    def descendants(self):
        for child in self.children:
            yield child
            yield from child.descendants()


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source, self.nodes, self.stack = source, [], []
        self.lines = [0]
        self.lines.extend(i + 1 for i, ch in enumerate(source) if ch == "\n")
        self.feed(source)
        self.close()

    def source_offset(self):
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def handle_starttag(self, tag, attrs):
        start = self.source_offset()
        content = start + len(self.get_starttag_text())
        node = Element(self.source, tag, dict(attrs), start, content, content, content)
        self.nodes.append(node)
        if self.stack:
            self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i].tag == tag:
                start = self.source_offset()
                node = self.stack[i]
                node.content_end = start
                node.end = self.source.index(">", start) + 1
                del self.stack[i:]
                break

    def by_id(self, ident):
        found = [n for n in self.nodes if n.attrs.get("id") == ident]
        assert len(found) == 1, f"id={ident!r}: 要素が{len(found)}個"
        return found[0]


def element(html, ident):
    return Document(html).by_id(ident)


def disclosure_parts(html, ident):
    """(閉じても残る見出しと要点, 本文)を返す。native detailsも扱う。"""
    row = element(html, ident)
    if row.tag == "details":
        assert row.children and row.children[0].tag == "summary", ident
        summary = row.children[0]
        return summary.html, html[summary.end:row.content_end]
    assert "data-disclosure" in row.attrs, ident
    headings = [n for n in row.children if n.tag in ("h2", "h3", "h4")]
    panels = [n for n in row.children if n.has_class("more-body")]
    assert len(headings) == len(panels) == 1, ident
    panel = panels[0]
    assert panel.attrs.get("id") == ident + "-panel", ident
    assert "hidden" not in panel.attrs, "JavaScriptなしでは本文を表示する"
    visible = html[row.content_start:panel.start] + html[panel.end:row.content_end]
    return visible, panel.inner


def more_bodies(html):
    """native/拡張後のどちらでも閉じる本文の要素一覧。"""
    return [n for n in Document(html).nodes if n.has_class("more-body")]


def without_more_bodies(html):
    """.more-bodyだけを除き、閉じても残る要点・警告の検査用HTMLを返す。"""
    result, cursor = [], 0
    for body in more_bodies(html):
        if body.start >= cursor:
            result.append(html[cursor:body.start])
            cursor = body.end
    result.append(html[cursor:])
    return "".join(result)
