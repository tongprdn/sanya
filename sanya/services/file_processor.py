"""Extract text from PDFs (PyMuPDF) or scanned images (Google Cloud Vision)."""
import fitz  # PyMuPDF


def extract_from_pdf(data: bytes) -> str:
    """Extract text from a digital PDF."""
    doc = fitz.open(stream=data, filetype="pdf")
    return "\n".join(page.get_text() for page in doc)


def extract_from_image(data: bytes) -> str:
    """Extract text from a scanned image using Google Cloud Vision."""
    from google.cloud import vision

    client = vision.ImageAnnotatorClient()
    image = vision.Image(content=data)
    response = client.document_text_detection(image=image)

    if response.error.message:
        raise RuntimeError(f"Cloud Vision error: {response.error.message}")

    return response.full_text_annotation.text


def extract_text(data: bytes, filename: str) -> str:
    """Auto-detect file type and extract text."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return extract_from_pdf(data)
    if lower.endswith((".jpg", ".jpeg", ".png", ".webp")):
        return extract_from_image(data)
    raise ValueError(f"Unsupported file type: {filename}")
