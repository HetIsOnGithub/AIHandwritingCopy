
from pathlib import Path
import pymupdf
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

FONTS = {
    "1": ("Ink Free", r"C:\Windows\Fonts\Inkfree.ttf"),
    "2": ("Segoe Print", r"C:\Windows\Fonts\segoepr.ttf"),
    "3": ("Comic Sans", r"C:\Windows\Fonts\comic.ttf"),
}
INKS = {"1": ("Blue", "#243b63"), "2": ("Black", "#202020")}
PAPERS = {"1": ("Notebook", "#fffdf5"), "2": ("White", "#ffffff")}

WIDTH, HEIGHT = 1240, 1754
LEFT, TOP = 115, 125
BOTTOM = HEIGHT - 100


def extract_pdf_text(path):
    with pymupdf.open(path) as document:
        return "\n".join(page.get_text() for page in document)


def load_text():
    choice = input("1. Type text\n2. Read PDF\nChoose [1]: ").strip() or "1"
    if choice == "2":
        path = Path(input("PDF path: ").strip().strip('"'))
        if not path.is_file() or path.suffix.lower() != ".pdf":
            print("PDF file not found.")
            return ""
        try:
            text = extract_pdf_text(path)
        except Exception as error:
            print(f"Could not read PDF: {error}")
            return ""
        if not text.strip():
            print("No selectable text found. OCR is not implemented yet.")
            return ""
        print("\n--- Extracted text preview ---\n", text[:2000])
        if input("\nUse this text? [Y/n]: ").strip().lower() == "n":
            return ""
        return text

    print("Enter text. Empty line finishes input.")
    lines = []
    while True:
        line = input()
        if not line:
            break
        lines.append(line)
    return "\n".join(lines)


def new_page(paper):
    image = Image.new("RGB", (WIDTH, HEIGHT), paper)
    draw = ImageDraw.Draw(image)
    if paper == "#fffdf5":
        for y in range(TOP + 20, HEIGHT - 80, 55):
            draw.line((70, y, WIDTH - 70, y), fill="#dce8f4", width=2)
        draw.line((LEFT - 25, 70, LEFT - 25, HEIGHT - 70),
                  fill="#e7aaaa", width=2)
    return image, draw


def create_pages(text, font_path, size, spacing, ink, paper):
    font = ImageFont.truetype(font_path, size)
    max_width = WIDTH - LEFT - 80
    images = []
    image, draw = new_page(paper)
    y = TOP

    def save_current():
        images.append(image.copy())

    for paragraph in text.splitlines() or [""]:
        words = paragraph.split()
        current = ""
        lines = []

        for word in words:
            candidate = f"{current} {word}".strip()
            if draw.textlength(candidate, font=font) <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)

        for line in lines or [""]:
            if y + spacing > BOTTOM:
                save_current()
                image, draw = new_page(paper)
                y = TOP
            draw.text((LEFT, y), line, font=font, fill=ink)
            y += spacing

        y += 8

    save_current()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    for index, page in enumerate(images, start=1):
        path = OUTPUT_DIR / f"handwriting_page_{index:03}.png"
        page.save(path)
        paths.append(path)
    return paths


def main():
    print("AI-HandwritingCopy - Multi-page Prototype")
    text = load_text()
    if not text.strip():
        print("No usable text.")
        return

    print("\nStyles: 1 Ink Free, 2 Segoe Print, 3 Comic Sans")
    style = FONTS.get(input("Style [1]: ").strip() or "1", FONTS["1"])
    size = max(20, min(44, int(input("Font size [34]: ").strip() or "34")))
    spacing = max(40, min(75, int(input("Line spacing [55]: ").strip() or "55")))
    ink = INKS.get(input("Ink: 1 Blue, 2 Black [1]: ").strip() or "1", INKS["1"])
    paper = PAPERS.get(input("Paper: 1 Notebook, 2 White [1]: ").strip() or "1", PAPERS["1"])

    paths = create_pages(text, style[1], size, spacing, ink[1], paper[1])
    print(f"\nGenerated {len(paths)} page(s):")
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
