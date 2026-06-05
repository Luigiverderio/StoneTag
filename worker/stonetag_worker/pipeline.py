from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import os
import tempfile

from .api.stonetag_api_client import resolve_code_with_server
from .files.renamer import salvar_com_nome
from .image.rotator import corrigir_orientacao
from .ocr.tesseract_service import text_preview_from_image


def process_images(payload: dict, emit) -> None:
    images = [Path(item) for item in payload.get("images", [])]
    output_dir = Path(payload["output_dir"])
    server_url = payload["server_url"]
    access_token = payload["access_token"]

    with tempfile.TemporaryDirectory(prefix="stonetag_worker_") as temp_dir:
        rotated_dir = Path(temp_dir) / "rotacionadas"

        for index, image in enumerate(images, start=1):
            try:
                emit("image_started", index=index, total=len(images), file=str(image))

                with open(os.devnull, "w", encoding="utf-8") as devnull:
                    with redirect_stdout(devnull), redirect_stderr(devnull):
                        corrected = Path(corrigir_orientacao(str(image), pasta_saida=rotated_dir))

                emit("orientation_done", file=str(image), corrected_file=str(corrected))

                preview = text_preview_from_image(corrected)
                emit("ocr_done", file=str(image), text_preview=preview)

                server_data = resolve_code_with_server(server_url, access_token, corrected)
                code = server_data["codigo"]
                emit(
                    "server_resolved",
                    file=str(image),
                    code=code,
                    used_images=server_data.get("used_images"),
                    remaining_images=server_data.get("remaining_images"),
                    monthly_image_limit=server_data.get("monthly_image_limit"),
                )

                output_path = salvar_com_nome(corrected, code, output_dir)
                emit("renamed", file=str(image), output_file=str(output_path), code=code)
            except Exception as exc:
                emit("error", file=str(image), message=str(exc))

    emit("done", total=len(images))
