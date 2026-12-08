import base64
import json


def decodificar_payload(token: str) -> dict:
    jwt = token.split(" ")[-1]
    segmento = jwt.split(".")[1]
    segmento += "=" * (-len(segmento) % 4)
    return json.loads(base64.urlsafe_b64decode(segmento))


def normalizar_token(raw: str) -> str:
    s = raw.strip()
    while s.lower().startswith("bearer "):
        s = s[len("bearer "):].strip()
    return f"Bearer {s}"
