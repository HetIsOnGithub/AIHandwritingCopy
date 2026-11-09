
from pathlib import Path
import re
import pymupdf
import pytesseract
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance, ImageFilter

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

FONTS = {"1": ("Ink Free", r"C:\Windows\Fonts\Inkfree.ttf"), "2": ("Segoe Print", r"C:\Windows\Fonts\segoepr.ttf"), "3": ("Comic Sans", r"C:\Windows\Fonts\comic.ttf")}
INKS = {"1": ("Blue", "#243b63"), "2": ("Black", "#202020")}
PAPERS = {"1": ("Notebook", "#fffdf5"), "2": ("White", "#ffffff")}
WIDTH, HEIGHT, LEFT, TOP = 1240, 1754, 115, 125


def clean_ocr_text(text):
    paragraphs = []
    current = []
    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            current.append(line)
        elif current:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return "\n\n".join(paragraphs)


def ocr_image(image):
    image = ImageOps.exif_transpose(image).convert("RGB")
    image = ImageOps.grayscale(image)
    image = ImageOps.autocontrast(image)
    if image.width < 1800:
        scale = min(2, 1800 / image.width)
        image = image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)
    image = ImageEnhance.Contrast(image).enhance(1.25)
    image = image.filter(ImageFilter.SHARPEN)
    text = pytesseract.image_to_string(image, config="--oem 3 --psm 6")
    return clean_ocr_text(text)


def extract_input(path):
    if path.suffix.lower() == ".pdf":
        output = []
        with pymupdf.open(path) as doc:
            for page in doc:
                text = page.get_text().strip()
                if not text:
                    pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False)
                    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                    text = ocr_image(image)
                else:
                    text = clean_ocr_text(text)
                output.append(text)
        return "\n\n".join(part for part in output if part)
    with Image.open(path) as image:
        return ocr_image(image)


def load_text():
    choice = input("1. Type text\n2. Read PDF or image\nChoose [1]: ").strip() or "1"
    if choice == "1":
        print("Enter text. Empty line finishes input.")
        lines = []
        while True:
            line = input()
            if not line:
                break
            lines.append(line)
        return "\n".join(lines)
    path = Path(input("Full file path: ").strip().strip('"'))
    if not path.is_file() or path.suffix.lower() not in {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}:
        print("File not found or unsupported format.")
        return ""
    try:
        text = extract_input(path)
    except Exception as error:
        print(f"Could not read file: {error}")
        return ""
    if not text.strip():
        print("No text detected. Try a clearer scan.")
        return ""
    print("\n--- OCR preview (first 3000 characters) ---\n")
    print(text[:3000])
    return text if input("\nUse this text? [Y/n]: ").strip().lower() != "n" else ""


def new_page(paper):
    image = Image.new("RGB", (WIDTH, HEIGHT), paper)
    draw = ImageDraw.Draw(image)
    if paper == "#fffdf5":
        for y in range(TOP + 20, HEIGHT - 80, 55):
            draw.line((70, y, WIDTH - 70, y), fill="#dce8f4", width=2)
        draw.line((LEFT - 25, 70, LEFT - 25, HEIGHT - 70), fill="#e7aaaa", width=2)
    return image, draw


def create_pages(text, font_path, size, spacing, ink, paper):
    font = ImageFont.truetype(font_path, size)
    pages, image, draw, y = [], *new_page(paper), TOP
    max_width, bottom = WIDTH - LEFT - 80, HEIGHT - 100
    for paragraph in text.splitlines() or [""]:
        lines, current = [], ""
        for word in paragraph.split():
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
            if y + spacing > bottom:
                pages.append(image.copy())
                image, draw = new_page(paper)
                y = TOP
            draw.text((LEFT, y), line, font=font, fill=ink)
            y += spacing
        y += 8
    pages.append(image.copy())
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, page in enumerate(pages, 1):
        path = OUTPUT_DIR / f"handwriting_page_{i:03}.png"
        page.save(path)
        paths.append(path)
    return paths


def main():
    text = load_text()
    if not text.strip():
        print("No usable text.")
        return
    style = FONTS.get(input("Style: 1 Ink Free, 2 Segoe Print, 3 Comic Sans [1]: ").strip() or "1", FONTS["1"])
    size = max(20, min(44, int(input("Font size [34]: ").strip() or "34")))
    spacing = max(40, min(75, int(input("Line spacing [55]: ").strip() or "55")))
    ink = INKS.get(input("Ink: 1 Blue, 2 Black [1]: ").strip() or "1", INKS["1"])
    paper = PAPERS.get(input("Paper: 1 Notebook, 2 White [1]: ").strip() or "1", PAPERS["1"])
    paths = create_pages(text, style[1], size, spacing, ink[1], paper[1])
    print(f"Generated {len(paths)} page(s):")
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
