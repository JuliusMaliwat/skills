"""Turns a digest (digests/YYYY-MM-DD.md, the format in RUN.md) into the HTML of the email, on stdout.

No background and no text color, so the mail client applies its light or dark theme (Gmail drops media queries), and one
gray readable on both. Standard library only. A digest that breaks the format exits 1 and names what is missing, so the run
fixes the Markdown instead of sending a broken email.
"""
import re
import sys
from datetime import date
from html import escape
from pathlib import Path

SANS = "system-ui,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
TEXT = "margin:0 0 16px;font:400 19px/30px Spectral,Georgia,serif;"
SMALL = f"font:400 15px/22px {SANS};color:#767676;"

# shortcut: labels exist in English and Italian only; add a language here when a reader asks for it.
LANGUAGES = {
    "en": {
        "heading": "Discovery of", "title": "Discovery",
        "days": "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(),
        "months": "January February March April May June July August September October November December".split(),
        "date": "{weekday} {month} {day}, {year}",
        "why": "Why it's here", "change": "What changes for you", "step": "First step", "area": "Area",
        "effort": "Effort", "source": "Source", "bubble": "Outside the bubble", "note": "Writing idea",
        "unread": "Sources not read: ", "go": "Go&nbsp;to&nbsp;the&nbsp;source",
        "deeper": "To go deeper, write in chat: go deeper on 3 from today.",
    },
    "it": {
        "heading": "Scoperta del", "title": "Scoperta",
        "days": "Lunedì Martedì Mercoledì Giovedì Venerdì Sabato Domenica".split(),
        "months": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(),
        "date": "{weekday} {day} {month} {year}",
        "why": "Perché è qui", "change": "Cosa cambia per te", "step": "Primo passo", "area": "Ambito",
        "effort": "Sforzo", "source": "Fonte", "bubble": "Fuori bolla", "note": "Spunto per",
        "unread": "Fonti non lette: ", "go": "Vai&nbsp;alla&nbsp;fonte",
        "deeper": "Per andare a fondo, scrivi in chat: approfondisci la 3 di oggi.",
    },
}
REQUIRED = ("why", "change", "step", "area", "effort", "source")


def parse(md):
    """(language, date, items, closing lines): the text after the items, or the one line of an empty day."""
    head, *blocks = re.split(r"^## ", md.strip(), flags=re.M)
    for lang, words in LANGUAGES.items():
        m = re.match(rf"# {words['heading']} (\d{{4}}-\d\d-\d\d)\s*", head)
        if m:
            break
    else:
        raise ValueError("the first line must be " + " or ".join(f"'# {w['heading']} YYYY-MM-DD'" for w in LANGUAGES.values()))
    L = LANGUAGES[lang]
    keys = {L[k]: k for k in (*REQUIRED, "bubble")}
    closing = [l.strip() for l in head[m.end():].splitlines() if l.strip()]
    items = []
    for n, block in enumerate(blocks, 1):
        title, *lines = block.splitlines()
        if not title.startswith(f"{n}. "):
            raise ValueError(f"item {n}: the title must start with '{n}. ', found '{title}'")
        fields, what = {}, []
        for line in filter(None, map(str.strip, lines)):
            label, colon, value = line.removeprefix("- ").partition(": ")
            key = keys.get(label) or ("note" if label.startswith(L["note"]) else None)
            if line.startswith("- ") and colon and key:
                fields[key] = (label, value.strip())
            elif line.startswith(L["unread"]) and n == len(blocks):
                closing.append(line)
            elif fields:
                raise ValueError(f"item {n}: unexpected line '{line}'")
            else:
                what.append(line)
        missing = [L[k] for k in REQUIRED if not fields.get(k, ("", ""))[1]] + ([] if what else ["what it is"])
        if missing:
            raise ValueError(f"item {n}: missing {', '.join(missing)}")
        if not re.match(r"https?://\S+$", fields["source"][1]):
            raise ValueError(f"item {n}: {L['source']} must be one http(s) URL")
        items.append({"title": title.strip(), "what": " ".join(what), **fields})
    return lang, date.fromisoformat(m[1]), items, closing


def text(s):
    return escape(s.replace("`", ""), quote=False)


def card(i, L):
    url = escape(i["source"][1])

    def labelled(key, tail=""):
        label, value = i[key]
        return f'<p style="{TEXT}"><b>{text(label)}:</b> {text(value)}{tail}</p>'

    source = f' <a href="{url}" style="color:inherit;text-decoration:underline;">{L["go"]}</a>'
    return (
        f'<tr><td style="padding:24px 0 12px;">\n'
        f'<h2 style="margin:0 0 4px;font:700 21px/27px {SANS};">'
        f'<a href="{url}" style="color:inherit;text-decoration:none;">{text(i["title"])}</a></h2>\n'
        f'<p style="margin:0 0 14px;{SMALL}">{text(i["area"][1])}, {text(i["effort"][1])}</p>\n'
        f'<p style="{TEXT}">{text(i["what"])}</p>'
        + labelled("why") + labelled("change") + labelled("step", source)
        + (labelled("note") if i.get("note") else "")
        + "</td></tr>\n"
    )


def page(title, day, cards, closing, lang="en"):
    """The frame of the email: title, date, the cards, the closing lines."""
    L = LANGUAGES[lang]
    when = L["date"].format(weekday=L["days"][day.weekday()], day=day.day, month=L["months"][day.month - 1], year=day.year)
    return (
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="color-scheme" content="light dark"><title>'
        f'{title}</title></head>\n'
        '<body style="margin:0;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0">'
        '<tr><td align="center" style="padding:0 20px;">\n'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:640px;text-align:left;">\n'
        f'<tr><td style="padding:48px 0 16px;"><h1 style="margin:0;font:700 28px/34px {SANS};">{title}</h1>\n'
        f'<p style="margin:8px 0 0;font:400 16px/24px {SANS};color:#767676;">{when}</p></td></tr>\n'
        + "".join(cards)
        + f'<tr><td style="padding:24px 0 64px;{SMALL}">{"<br>".join(map(text, closing))}</td></tr>\n'
        "</table></td></tr></table></body></html>\n"
    )


def render(md):
    lang, day, items, closing = parse(md)
    L = LANGUAGES[lang]
    if items:
        closing.append(L["deeper"])
    return page(L["title"], day, (card(i, L) for i in items), closing, lang)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    try:
        sys.stdout.write(render(Path(sys.argv[1]).read_text(encoding="utf-8")))
    except ValueError as e:
        sys.exit(f"{sys.argv[1]}: {e}")
