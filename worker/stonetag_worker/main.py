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


if __name__ == "__main__":
    raise SystemExit(main())
