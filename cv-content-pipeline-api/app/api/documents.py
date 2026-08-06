import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.models.document import (
    DocumentExtractionResponse,
    PageExtraction,
)
from app.services.pdf_extractor import (
    PDFExtractionError,
    extract_pdf_text,
)


router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)

MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/x-pdf",
}


async def save_upload_to_temporary_file(
    uploaded_file: UploadFile,
) -> Path:
    """
    Enregistre le fichier envoyé dans un fichier temporaire.

    Le contenu est lu par morceaux afin d'éviter de charger
    tout le PDF en mémoire.
    """

    total_size = 0

    temporary_file = tempfile.NamedTemporaryFile(
        suffix=".pdf",
        delete=False,
    )

    temporary_path = Path(temporary_file.name)

    try:
        while chunk := await uploaded_file.read(1024 * 1024):
            total_size += len(chunk)

            if total_size > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                    detail=(
                        "Le fichier dépasse la taille maximale "
                        "autorisée de 10 Mo."
                    ),
                )

            temporary_file.write(chunk)

    except Exception:
        temporary_file.close()
        temporary_path.unlink(missing_ok=True)
        raise

    finally:
        temporary_file.close()

    if total_size == 0:
        temporary_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le fichier envoyé est vide.",
        )

    return temporary_path


@router.post(
    "/extract",
    response_model=DocumentExtractionResponse,
    summary="Extraire le texte d'un CV PDF",
)
async def extract_document(
    file: UploadFile = File(...),
) -> DocumentExtractionResponse:
    filename = file.filename or "document.pdf"

    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Seuls les fichiers PDF sont acceptés.",
        )

    if (
        file.content_type
        and file.content_type not in ALLOWED_CONTENT_TYPES
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Le type de fichier envoyé n'est pas "
                "un document PDF valide."
            ),
        )

    temporary_path: Path | None = None

    try:
        temporary_path = await save_upload_to_temporary_file(file)

        extracted_document = extract_pdf_text(
            temporary_path,
        )

        page_details = [
            PageExtraction(
                page_number=page.page_number,
                text=page.text,
                characters=page.characters,
            )
            for page in extracted_document.pages
        ]

        return DocumentExtractionResponse(
            filename=filename,
            content_type=file.content_type or "application/pdf",
            pages=len(extracted_document.pages),
            characters=extracted_document.characters,
            method=extracted_document.method,
            text=extracted_document.text,
            page_details=page_details,
        )

    except HTTPException:
        raise

    except PDFExtractionError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Une erreur interne est survenue "
                "pendant le traitement du document."
            ),
        ) from error

    finally:
        await file.close()

        if temporary_path:
            try:
                os.remove(temporary_path)
            except FileNotFoundError:
                pass