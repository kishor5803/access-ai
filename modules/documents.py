import os
from PIL import Image, ImageEnhance, ImageFilter
import pytesseract

def extract_text(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".txt":
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(path)
            return "\n\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as e:
            raise RuntimeError("PDF extraction failed. Install pypdf and ensure the PDF contains selectable text.") from e
    if ext == ".docx":
        from docx import Document
        doc = Document(path)
        return "\n".join(p.text for p in doc.paragraphs)
    if ext in (".png", ".jpg", ".jpeg"):
        image = Image.open(path).convert("RGB")
        image = ImageEnhance.Contrast(image).enhance(1.5)
        image = image.filter(ImageFilter.SHARPEN)
        try:
            return pytesseract.image_to_string(image, lang="eng+kan")
        except Exception as e:
            raise RuntimeError("Tesseract OCR is unavailable. Install Tesseract and the Kannada language pack.") from e
    raise RuntimeError("Unsupported document type.")
