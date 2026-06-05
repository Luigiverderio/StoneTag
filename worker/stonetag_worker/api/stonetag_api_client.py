from pathlib import Path

import requests

from ..files.renamer import limpar_codigo


def resolve_code_with_server(server_url: str, access_token: str, image_path: Path) -> dict:
    server_url = server_url.rstrip("/")
    image_path = Path(image_path)

    with image_path.open("rb") as image_file:
        response = requests.post(
            f"{server_url}/extract",
            headers={"Authorization": f"Bearer {access_token}"},
            files={"image": (image_path.name, image_file, "application/octet-stream")},
            timeout=180,
        )

    if not response.ok:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        raise RuntimeError(str(detail))

    data = response.json()
    data["codigo"] = limpar_codigo(str(data.get("codigo", "")))
    if data["codigo"] == "":
        raise RuntimeError("Codigo vazio retornado pelo servidor.")
    return data
