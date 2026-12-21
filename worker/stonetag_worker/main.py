import json
import sys

from .pipeline import process_images


def emit(event_type: str, **payload) -> None:
    print(json.dumps({"type": event_type, **payload}, ensure_ascii=False), flush=True)


def handle_message(payload: dict) -> None:
    message_type = payload.get("type")
    if message_type != "process_images":
        raise ValueError(f"Tipo de mensagem invalido: {message_type}")
    process_images(payload, emit)


def main() -> int:
    # Garante UTF-8 na conversa com o app desktop. O lado Rust/Tauri sempre
    # le e escreve em UTF-8. No Windows, stdin/stdout herdam a code page
    # regional da maquina (ex.: cp1252), o que faz o Rust falhar com
    # "stream did not contain valid UTF-8" e pode gerar OSError [Errno 22]
    # ao escrever acentos (ex.: caminho de foto com "Area de Trabalho").
    for stream in (sys.stdin, sys.stdout):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass

    for line in sys.stdin:
        line = line.strip()
        if line == "":
            continue

        try:
            payload = json.loads(line)
            handle_message(payload)
        except Exception as exc:
            emit("error", message=str(exc))

    return 0
