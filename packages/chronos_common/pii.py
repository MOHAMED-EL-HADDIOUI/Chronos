import re
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
def mask_pii(text: str) -> str:
    text = EMAIL.sub("[email]", text)
    return re.sub(r"\b\d{13,19}\b","[card]", text)
