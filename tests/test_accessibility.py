"""An automated subset of the accessibility checks (requirements 2.1.9 and 2.5.3).

Each page is rendered and read as HTML; the checks are the ones a machine can make: page language and title, one main landmark, one h1,
headings that do not skip a level, a label (or aria-label) on every field, text on every button and link, alternative text on every
image, no positive tabindex, no mouse-only handlers on elements a keyboard cannot reach. They do NOT replace a conformance audit or a
walk-through with a keyboard and a screen reader, which the team has not done (see the Chapter 13 report, divergence record DR-12).

Run:  python -m unittest discover -s tests -t .
"""
import unittest
from html.parser import HTMLParser

try:
    from tests.webhelper import make_client
except ImportError:  # Flask is the only non-standard dependency
    make_client = None

PAGES = ["/login", "/register", "/", "/achievements", "/garden", "/account", "/consent"]
FIELD_TYPES_WITH_NO_LABEL = {"hidden", "submit", "button", "image"}
INTERACTIVE = {"a", "button", "input", "select", "textarea", "summary", "label"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lang = self.title = ""
        self.in_title = False
        self.mains = 0
        self.headings = []
        self.fields, self.label_for, self.wrapped_fields = [], set(), 0
        self.problems = []
        self._label_depth = 0
        self._text_stack = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang", "")
        if tag == "title":
            self.in_title = True
        if tag == "main" or a.get("role") == "main":
            self.mains += 1
        if tag in ("h1", "h2", "h3", "h4"):
            self.headings.append(int(tag[1]))
        if tag == "label":
            self._label_depth += 1
            if a.get("for"):
                self.label_for.add(a["for"])
        if tag in ("input", "select", "textarea") and a.get("type", "text") not in FIELD_TYPES_WITH_NO_LABEL and "trap" not in a.get("class", ""):
            self.fields.append((a.get("id"), a.get("aria-label") or a.get("aria-labelledby") or a.get("title"), self._label_depth > 0, a.get("name")))
        if tag == "img" and "alt" not in a:
            self.problems.append("image without alt: %s" % a.get("src", ""))
        if a.get("tabindex", "0").lstrip("-").isdigit() and int(a.get("tabindex", "0")) > 0:
            self.problems.append("positive tabindex on <%s>" % tag)
        if ("onclick" in a) and tag not in INTERACTIVE and a.get("role") not in ("button", "link") and "tabindex" not in a:
            self.problems.append("mouse-only handler on <%s>" % tag)
        if tag in ("button", "a"):
            self._text_stack.append([tag, a.get("aria-label") or a.get("title") or "", a.get("href", ""), ""])

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "label":
            self._label_depth -= 1
        if tag in ("button", "a") and self._text_stack:
            kind, label, href, text = self._text_stack.pop()
            if not (label or text.strip()) and not (kind == "a" and not href):
                self.problems.append("<%s> with no text" % kind)

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        for item in self._text_stack:
            item[3] += data


@unittest.skipIf(make_client is None, "Flask not installed")
class TestAccessibilitySubset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        client = make_client()
        cls.pages = {}
        anon = make_client(login=False)
        for path in PAGES:
            source = anon if path in ("/login", "/register") else client
            response = source.get(path, follow_redirects=True)
            parser = Page()
            parser.feed(response.get_data(as_text=True))
            cls.pages[path] = (response.status_code, parser)

    def each(self):
        for path, (status, page) in self.pages.items():
            with self.subTest(path=path):
                self.assertLess(status, 400, path)
                yield page

    def test_every_page_declares_its_language_and_has_a_title(self):
        for page in self.each():
            self.assertTrue(page.lang)
            self.assertTrue(page.title.strip())

    def test_every_page_has_one_main_landmark_and_one_top_heading_without_skipped_levels(self):
        for page in self.each():
            self.assertEqual(page.mains, 1)
            self.assertEqual(page.headings.count(1), 1)
            for before, after in zip(page.headings, page.headings[1:]):
                self.assertLessEqual(after - before, 1, page.headings)

    def test_every_field_has_a_label_or_an_aria_label(self):
        for page in self.each():
            for ident, aria, wrapped, name in page.fields:
                self.assertTrue(aria or wrapped or (ident and ident in page.label_for), "field %s has no label" % (ident or name))

    def test_no_missing_alt_text_no_empty_buttons_or_links_no_positive_tabindex_no_mouse_only_handlers(self):
        for page in self.each():
            self.assertEqual(page.problems, [])


if __name__ == "__main__":
    unittest.main()
