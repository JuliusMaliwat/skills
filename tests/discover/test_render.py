import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "discover" / "scripts"))
import re
import unittest

import render

SAMPLE = (Path(__file__).parent / "sample.md").read_text(encoding="utf-8")


class Render(unittest.TestCase):
    def test_sample_has_its_cards_and_the_date(self):
        html = render.render(SAMPLE)
        self.assertEqual(html.count("<h2 "), 3)
        self.assertEqual(html.count("Go&nbsp;to&nbsp;the&nbsp;source"), 3)
        self.assertIn("Monday December 14, 2026", html)
        self.assertIn('<html lang="en">', html)
        self.assertNotIn("Outside the bubble", html)

    def test_leaves_light_and_dark_to_the_mail_client(self):
        html = render.render(SAMPLE)
        self.assertNotIn("background", html)
        self.assertNotIn("bgcolor", html)
        self.assertEqual(set(re.findall(r"color:([^;]+);", html)), {"inherit", "#767676"})

    def test_escapes_text_and_links(self):
        md = SAMPLE.replace("2. Atlas", "2. <b>Atlas</b> & `co`").replace("https://github.com/example/atlas", 'https://x.y/?a=1&b="2"')
        html = render.render(md)
        self.assertIn("2. &lt;b&gt;Atlas&lt;/b&gt; &amp; co<", html)
        self.assertIn('href="https://x.y/?a=1&amp;b=&quot;2&quot;"', html)

    def test_the_writing_idea_keeps_its_label_and_unread_sources_close(self):
        html = render.render(SAMPLE + "\nSources not read: r/programming\n")
        self.assertIn("<b>Writing idea for my blog:</b> what an agent", html)
        self.assertIn("Sources not read: r/programming<br>To go deeper", html)

    def test_italian(self):
        md = (SAMPLE.replace("# Discovery of", "# Scoperta del").replace("Why it's here", "Perché è qui")
              .replace("What changes for you", "Cosa cambia per te").replace("First step", "Primo passo")
              .replace("Area:", "Ambito:").replace("Effort", "Sforzo").replace("Source:", "Fonte:")
              .replace("Outside the bubble", "Fuori bolla").replace("Writing idea for my blog", "Spunto per il mio blog"))
        html = render.render(md)
        self.assertIn("Lunedì 14 dicembre 2026", html)
        self.assertIn("<b>Spunto per il mio blog:</b>", html)
        self.assertIn("approfondisci la 3 di oggi", html)

    def test_empty_day(self):
        html = render.render("# Discovery of 2026-12-18\n\nNothing worth your morning today.\n\nSources not read: HN\n")
        self.assertIn("Friday December 18, 2026", html)
        self.assertIn("Nothing worth your morning today.<br>Sources not read: HN</td>", html)

    def test_a_broken_item_is_named(self):
        for old, new, message in [
            ("- Why it's here: 824", "- Signal: 824", "item 2"),
            ("- Source: https://github.com/example/atlas", "- Source: atlas", "item 2: Source"),
            ("## 2. Atlas", "## 3. Atlas", "item 2: the title"),
            ("# Discovery of", "# Digest of", "first line"),
        ]:
            with self.subTest(new), self.assertRaisesRegex(ValueError, message):
                render.parse(SAMPLE.replace(old, new))


if __name__ == "__main__":
    unittest.main()
