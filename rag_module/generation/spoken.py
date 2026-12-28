"""Helpers to split, sanitize and derive the oral ``spoken_text`` stream."""

from __future__ import annotations

import re
import unicodedata

_FR_WORDS = {
    "le", "la", "les", "un", "une", "des", "du", "de", "et", "est", "ce", "cette",
    "que", "qui", "quoi", "pourquoi", "comment", "dans", "avec", "pour", "pas",
    "mon", "ma", "mes", "ton", "ta", "tes", "son", "sa", "ses", "je", "tu", "il",
    "elle", "nous", "vous", "ils", "elles", "sur", "sous", "au", "aux", "en",
    "erreur", "code", "fonction", "corriger", "correction", "explique", "probleme",
    "ligne", "liste", "indice", "valeur", "resultat", "doit", "peux", "faut",
}
_EN_WORDS = {
    "the", "a", "an", "and", "or", "is", "are", "was", "be", "to", "of", "in",
    "on", "for", "with", "this", "that", "it", "you", "your", "i", "we", "they",
    "what", "why", "how", "does", "do", "not", "can", "should", "code", "error",
    "function", "fix", "correction", "explain", "problem", "line", "list", "index",
    "value", "result", "because", "when", "try", "use", "instead",
}

_SOURCE_CITATION_RE = re.compile(r"\[\s*(?:source|doc|documentation)\s*\d+\s*\]", re.IGNORECASE)
_PAREN_CITATION_RE = re.compile(r"\(\s*(?:source|doc|documentation)\s*\d+\s*\)", re.IGNORECASE)
_FENCED_CODE_RE = re.compile(r"```.*?```", re.DOTALL)
_INLINE_CODE_RE = re.compile(r"`([^`]*)`")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s*", re.MULTILINE)
_LIST_MARKER_RE = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+|[•●▪]\s*)", re.MULTILINE)
_EMPHASIS_RE = re.compile(r"[*_~]{1,3}")
_SPOKEN_MARKER_RE = re.compile(
    r"(?im)^[^\S\n]*(?:[#>*_\-]+[^\S\n]*)?"
    r"SPOKEN(?:[^\S\n]+TEXT)?[^\S\n]*[:：][^\S\n]*\*{0,2}[^\S\n]*"
)
_SPOKEN_MARKER_INLINE_RE = re.compile(r"(?i)\bSPOKEN(?:\s+TEXT)?\s*[:：]\s*")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")

_FALLBACK_TEMPLATES = {
    "fr": {
        "default": (
            "J'ai analysé ton code et repéré un problème. "
            "Regarde la ligne surlignée dans l'éditeur, essaie la correction proposée, "
            "puis relance les tests pour vérifier."
        ),
        "clean": (
            "Ton code semble correct d'après mon analyse. "
            "Tu peux lancer les tests pour confirmer que tout fonctionne."
        ),
        "syntax_error": (
            "Il y a une erreur de syntaxe dans ton code. "
            "Vérifie la ligne surlignée, notamment les deux-points et l'indentation, "
            "puis relance l'analyse."
        ),
    },
    "en": {
        "default": (
            "I analyzed your code and found an issue. "
            "Look at the highlighted line, try the suggested correction, "
            "then run the tests again to verify the fix."
        ),
        "clean": (
            "Your code looks correct according to my analysis. "
            "You can run the tests to confirm that everything works."
        ),
        "syntax_error": (
            "There is a syntax error in your code. "
            "Check the highlighted line, especially missing colons or indentation, "
            "then run the analysis again."
        ),
    },
}


def _strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")


def detect_language(text: str | None, default: str = "en") -> str:
    """Return ``fr`` or ``en`` from a rough lexical analysis of ``text``."""
    if not text or not text.strip():
        return default
    if re.search(r"[àâäçéèêëîïôöùûüÿœæ]", text.lower()):
        return "fr"
    folded = _strip_accents(text).lower()
    words = re.findall(r"[a-z']+", folded)
    fr_score = sum(1 for word in words if word in _FR_WORDS)
    en_score = sum(1 for word in words if word in _EN_WORDS)
    if fr_score > en_score:
        return "fr"
    if en_score > fr_score:
        return "en"
    return default


def normalize_language(language: str | None, question: str | None = None) -> str:
    lang = (language or "auto").strip().lower()
    if lang.startswith("fr"):
        return "fr"
    if lang.startswith("en"):
        return "en"
    return detect_language(question, default="en")


def sanitize_spoken_text(
    text: str,
    language: str = "en",
    max_sentences: int = 4,
    max_chars: int = 650,
) -> str:
    """Turn any text into clean, markdown-free, code-punctuation-free speech."""
    if not text:
        return ""
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = _FENCED_CODE_RE.sub(" ", cleaned)
    cleaned = _MD_LINK_RE.sub(r"\1", cleaned)
    cleaned = _SOURCE_CITATION_RE.sub(" ", cleaned)
    cleaned = _PAREN_CITATION_RE.sub(" ", cleaned)
    cleaned = _INLINE_CODE_RE.sub(r" \1 ", cleaned)
    cleaned = _HTML_TAG_RE.sub(" ", cleaned)
    cleaned = _HEADING_RE.sub(" ", cleaned)
    cleaned = _LIST_MARKER_RE.sub(" ", cleaned)
    cleaned = re.sub(r"^\s*>+\s*", " ", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\|", " ", cleaned)
    cleaned = _EMPHASIS_RE.sub(" ", cleaned)
    # Normalize underscores (snake_case) and line breaks before stripping symbols.
    cleaned = cleaned.replace("_", " ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # Speak common code operators/functions in plain words instead of dropping them.
    lang = "fr" if str(language).lower().startswith("fr") else "en"
    if lang == "fr":
        operator_words = [
            (r"\+=", " plus égal "),
            (r"-=", " moins égal "),
            (r"!=", " différent de "),
            (r"==", " égal à "),
            (r":=", " deux-points égal "),
            (r"\*\*", " puissance "),
            (r"//", " division entière "),
            (r"\+", " plus "),
            (r"%", " modulo "),
            (r"/", " divisé par "),
            (r"\*", " fois "),
            (r"\blen\(\s*([^()]+?)\s*\)", r"la longueur de \1"),
            (r"\bstr\(\s*([^()]+?)\s*\)", r"la version texte de \1"),
            (r"\bint\(\s*([^()]+?)\s*\)", r"la version entière de \1"),
        ]
    else:
        operator_words = [
            (r"\+=", " plus equals "),
            (r"-=", " minus equals "),
            (r"!=", " not equals "),
            (r"==", " equals "),
            (r":=", " colon equals "),
            (r"\*\*", " to the power of "),
            (r"//", " integer division "),
            (r"\+", " plus "),
            (r"%", " modulo "),
            (r"/", " divided by "),
            (r"\*", " times "),
            (r"\blen\(\s*([^()]+?)\s*\)", r"the length of \1"),
            (r"\bstr\(\s*([^()]+?)\s*\)", r"the text form of \1"),
            (r"\bint\(\s*([^()]+?)\s*\)", r"the integer form of \1"),
        ]
    for pattern, replacement in operator_words:
        cleaned = re.sub(pattern, replacement, cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # Remove raw code punctuation while keeping natural sentence punctuation.
    cleaned = re.sub(r"[{}\[\]()=+*/\\^<>|#@$%&~]", " ", cleaned)
    cleaned = re.sub(r"\s*:\s*", " ", cleaned)
    cleaned = re.sub(r"\s*;\s*", ". ", cleaned)
    cleaned = re.sub(r"-{2,}", " ", cleaned)
    cleaned = re.sub(r"'{2,}", "", cleaned)
    cleaned = re.sub(r'"{1,}', "", cleaned)
    cleaned = re.sub(r"\s+([,.!?])", r"\1", cleaned)
    cleaned = re.sub(r"([,.!?])(?=[^\s])", r"\1 ", cleaned)
    cleaned = re.sub(r"\.{2,}", ".", cleaned)
    cleaned = re.sub(r"([,!?])\1+", r"\1", cleaned)
    # Drop section labels that may leak from Markdown into the oral summary.
    cleaned = re.sub(
        r"(?i)(^|(?<=[.!?])\s)(?:problem identification|problem|explanation|"
        r"suggested correction|correction|why this correction works|why it works|"
        r"sources|probl[eè]me|explication|correction sugg[eé]r[eé]e|"
        r"pourquoi cette correction fonctionne|pourquoi [cç]a fonctionne)\s*[:.\-]*\s*",
        r"\1",
        cleaned,
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    if not cleaned:
        return ""

    sentences = [part.strip() for part in _SENTENCE_SPLIT_RE.split(cleaned) if part.strip()]
    sentences = [s for s in sentences if len(re.findall(r"[A-Za-zÀ-ÿ0-9]", s)) >= 2]
    if not sentences:
        return ""
    sentences = sentences[:max_sentences]

    result = " ".join(sentences).strip()
    if len(result) > max_chars:
        cut = result[:max_chars]
        last_period = cut.rfind(".")
        if last_period >= max_chars * 0.4:
            result = cut[: last_period + 1]
        else:
            result = cut.rsplit(" ", 1)[0].rstrip(",;:") + "."

    if result and result[-1] not in ".!?":
        result += "."
    result = result[0].upper() + result[1:] if result else result
    return result


def _strip_sources_section(markdown: str) -> str:
    pattern = re.compile(
        r"(?im)(?:^|\n)\s*(?:#{1,6}\s*|\*\*\s*)?"
        r"(?:sources?|documentation|references?|références?|sources documentaires)"
        r"\s*:?\s*(?:\*\*)?\s*:?\s*(?:\n|$)"
    )
    match = pattern.search(markdown)
    if match:
        return markdown[: match.start()]
    return markdown


def derive_spoken_from_explanation(
    explanation: str,
    language: str = "en",
    detection: dict | None = None,
) -> str:
    """Deterministically derive a 2-4 sentence oral summary from the markdown."""
    detection = detection or {}
    lang = normalize_language(language)
    label = detection.get("predicted_label") or ""

    text = explanation or ""
    text = _strip_sources_section(text)
    text = _FENCED_CODE_RE.sub(" ", text)
    text = _MD_LINK_RE.sub(r"\1", text)
    text = _SOURCE_CITATION_RE.sub(" ", text)
    text = _PAREN_CITATION_RE.sub(" ", text)
    text = _HEADING_RE.sub(" ", text)
    text = _LIST_MARKER_RE.sub(" ", text)
    text = _EMPHASIS_RE.sub(" ", text)
    text = _INLINE_CODE_RE.sub(r" \1 ", text)
    text = re.sub(r"\|", " ", text)
    text = text.replace("_", " ")

    # Drop markdown heading labels that would otherwise run into the sentence.
    heading_words = (
        r"(?:problem identification|problem|explanation|suggested correction|correction|"
        r"why this correction works|why it works|identification du probl[eè]me|probl[eè]me|"
        r"explication|correction sugg[eé]r[eé]e|pourquoi cette correction fonctionne|"
        r"pourquoi [cç]a fonctionne)"
    )
    text = re.sub(rf"(?i)\b{heading_words}\b\s*[:.\-]*", " ", text)
    text = sanitize_spoken_text(text, lang, max_sentences=4, max_chars=520)

    sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(text) if s.strip()]
    sentences = [
        s for s in sentences
        if len(s.split()) >= 4
        and not re.search(r"(?i)\bsource\s*\d+\b|\bhttp\b|\bwww\.", s)
    ]

    template_key = "clean" if label == "clean" else ("syntax_error" if label == "syntax_error" else "default")
    template = _FALLBACK_TEMPLATES[lang][template_key]

    if not sentences:
        return template

    # Keep the most informative leading sentences (up to 3) and finish with the
    # short fallback template only when the derived text is too thin.
    spoken = " ".join(sentences[:3]).strip()
    if len(spoken) < 40 or len(_SENTENCE_SPLIT_RE.split(spoken)) < 2:
        spoken = f"{spoken.rstrip()} {template}".strip()
    return sanitize_spoken_text(spoken, lang, max_sentences=4, max_chars=650) or template


def split_explanation_and_spoken(raw: str) -> tuple[str, str]:
    """Split an LLM response into (markdown explanation, raw spoken part)."""
    if not raw:
        return "", ""
    text = raw.replace("\r\n", "\n").replace("\r", "\n").strip()
    marker = _SPOKEN_MARKER_RE.search(text)
    if marker is None:
        marker = _SPOKEN_MARKER_INLINE_RE.search(text)
    if marker is None:
        return text, ""

    explanation = text[: marker.start()].strip()
    spoken_raw = text[marker.end():].strip()
    # Clean accidental markdown fences or trailing separators around the split.
    explanation = re.sub(r"(?:\n\s*[-*_]{3,}\s*)+$", "", explanation).strip()
    spoken_raw = re.sub(r"^(?:\*\*|__|\s)+", "", spoken_raw).strip()
    if not explanation:
        explanation = text
    return explanation, spoken_raw


def build_spoken_fields(
    raw_answer: str,
    language: str,
    detection: dict | None = None,
) -> tuple[str, str, str]:
    """Return (explanation_markdown, spoken_text, detected_language)."""
    explanation, spoken_raw = split_explanation_and_spoken(raw_answer)
    lang = normalize_language(language, question=None)
    # If the model answered in the other language despite instructions, align
    # the detected language with the actual explanation for the TTS selector.
    detected = detect_language(explanation, default=lang)
    if lang not in ("fr", "en"):
        lang = detected
    if detected != lang and len(explanation) > 60:
        # Prefer the language actually produced so the voice never mismatches.
        lang = detected

    spoken = sanitize_spoken_text(spoken_raw, lang)
    sentence_count = len([s for s in _SENTENCE_SPLIT_RE.split(spoken) if s.strip()]) if spoken else 0
    if sentence_count < 2 or len(spoken) < 35:
        spoken = derive_spoken_from_explanation(explanation, lang, detection)
    return explanation, spoken, lang
