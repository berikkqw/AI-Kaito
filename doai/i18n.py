import json
import locale
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).parent / "i18n"
LANGUAGES = ("en", "ru", "kk")


def system_language() -> str:
    name = (locale.getlocale()[0] or "en").lower()
    code = "kk" if name.startswith("kazakh") else name[:2]
    return code if code in LANGUAGES else "en"


@lru_cache(maxsize=3)
def catalog(language: str) -> dict[str, str]:
    return json.loads((ROOT / f"{language}.json").read_text(encoding="utf-8"))


def tr(key: str, language: str = "en", **values: object) -> str:
    target = language if language in LANGUAGES else "en"
    return catalog(target)[key].format(**values)
