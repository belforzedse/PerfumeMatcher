import re
from html.parser import HTMLParser


class ProductHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_table = False
        self.in_row = False
        self.cell = None
        self.cell_parts = []
        self.row = {}
        self.details = {}
        self.paragraphs = []
        self.paragraph_parts = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.in_table = True
        elif tag == "tr" and self.in_table:
            self.in_row = True
            self.row = {}
        elif tag in ("th", "td") and self.in_row:
            self.cell = tag
            self.cell_parts = []
        elif tag == "p" and not self.in_table:
            self.paragraph_parts = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell_parts.append(data)
        elif self.paragraph_parts is not None:
            self.paragraph_parts.append(data)

    def handle_endtag(self, tag):
        if tag in ("th", "td") and self.cell == tag:
            self.row[tag] = " ".join(
                "".join(self.cell_parts).split()
            )
            self.cell = None

        elif tag == "tr" and self.in_row:
            if self.row.get("th") and self.row.get("td"):
                self.details[self.row["th"]] = self.row["td"]
            self.in_row = False

        elif tag == "table":
            self.in_table = False

        elif tag == "p" and self.paragraph_parts is not None:
            text = " ".join(
                "".join(self.paragraph_parts).split()
            )
            if text:
                self.paragraphs.append(text)
            self.paragraph_parts = None


def split_notes(value):
    return [
        part.strip()
        for part in re.split(r"[,،]", value or "")
        if part.strip()
    ]


def detect_gender(text):
    text = (
        str(text or "")
        .replace("ي", "ی")
        .replace("ك", "ک")
        .replace("\u200c", " ")
        .lower()
    )

    female = (
        "زن" in text
        or "خانم" in text
        or "بانوان" in text
        or bool(re.search(r"\b(female|women|woman)\b", text))
    )

    male = (
        "مرد" in text
        or "آقا" in text
        or bool(re.search(r"\b(male|men|man)\b", text))
    )

    if (
        "یونیسکس" in text
        or "یونی سکس" in text
        or "unisex" in text
        or "مشترک" in text
        or (female and male)
    ):
        return "unisex"

    if female:
        return "female"

    if male:
        return "male"

    return None


def parse_short_description(html):
    parser = ProductHTMLParser()
    parser.feed(html or "")

    data = parser.details

    top = split_notes(data.get("اسانس اولیه"))
    middle = split_notes(data.get("اسانس میانی"))
    base = split_notes(data.get("اسانس پایه"))

    suitable = " ".join(
        str(value)
        for key, value in data.items()
        if "مناسب" in key or "جنسیت" in key
    )

    gender = detect_gender(suitable)

    return {
        "brand": data.get("برند", ""),
        "temperament": data.get("طبع", ""),
        "family": data.get("گروه بویایی", ""),
        "gender": gender,
        "notes_top": top,
        "notes_middle": middle,
        "notes_base": base,
        "all_notes": list(dict.fromkeys(top + middle + base)),
        "description": "\n".join(parser.paragraphs),
    }
