import unicodedata


def norm(s: str) -> str:
    s = str(s).upper()
    s = s.replace("°", " ").replace("º", " ").replace("ª", " ")
    s = unicodedata.normalize("NFD", s)
    return " ".join("".join(c for c in s if unicodedata.category(c) != "Mn").split())
