from dataclasses import dataclass
from pathlib import Path

import fitz


MIN_TEXT_CHARACTERS_PER_PAGE = 30


class PDFExtractionError(RuntimeError):
    """Erreur levée lorsqu'un PDF ne peut pas être traité."""


@dataclass
class ExtractedPage:
    page_number: int
    text: str

    @property
    def characters(self) -> int:
        return len(self.text)


@dataclass
class ExtractedDocument:
    pages: list[ExtractedPage]
    method: str

    @property
    def text(self) -> str:
        sections = []

        for page in self.pages:
            clean_text = page.text.strip()

            if not clean_text:
                continue

            sections.append(
                f"--- Page {page.page_number} ---\n{clean_text}"
            )

        return "\n\n".join(sections)

    @property
    def characters(self) -> int:
        return sum(page.characters for page in self.pages)


def normalize_text(text: str) -> str:
    """
    Nettoie légèrement le texte extrait sans modifier son contenu.
    """

    lines = []

    for line in text.splitlines():
        clean_line = " ".join(line.split())

        if clean_line:
            lines.append(clean_line)

    return "\n".join(lines).strip()


def extract_pdf_text(file_path: Path) -> ExtractedDocument:
    """
    Extrait le texte natif d'un fichier PDF.

    Si trop peu de texte est détecté, le document est marqué
    comme nécessitant un OCR.
    """

    if not file_path.exists():
        raise PDFExtractionError(
            f"Le fichier {file_path} est introuvable."
        )

    try:
        document = fitz.open(file_path)
    except Exception as error:
        raise PDFExtractionError(
            "Impossible d'ouvrir le document PDF."
        ) from error

    try:
        if document.page_count == 0:
            raise PDFExtractionError(
                "Le document PDF ne contient aucune page."
            )

        extracted_pages: list[ExtractedPage] = []
        pages_with_enough_text = 0

        for page_index in range(document.page_count):
            page = document.load_page(page_index)

            raw_text = page.get_text("text")
            clean_text = normalize_text(raw_text)

            if len(clean_text) >= MIN_TEXT_CHARACTERS_PER_PAGE:
                pages_with_enough_text += 1

            extracted_pages.append(
                ExtractedPage(
                    page_number=page_index + 1,
                    text=clean_text,
                )
            )

        native_text_ratio = (
            pages_with_enough_text / document.page_count
        )

        method = (
            "native_pdf"
            if native_text_ratio >= 0.5
            else "ocr_required"
        )

        return ExtractedDocument(
            pages=extracted_pages,
            method=method,
        )

    except PDFExtractionError:
        raise

    except Exception as error:
        raise PDFExtractionError(
            "Une erreur est survenue pendant l'extraction du PDF."
        ) from error

    finally:
        document.close()