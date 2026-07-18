"""Text extraction and repeated phrase analysis for Book Phrase Analyzer."""

from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Iterable, List, Sequence, Tuple
import xml.etree.ElementTree as ET


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "for",
    "from", "had", "has", "have", "he", "her", "hers", "him", "his", "i",
    "if", "in", "into", "is", "it", "its", "me", "my", "no", "not", "of",
    "on", "or", "our", "ours", "she", "so", "than", "that", "the", "their",
    "theirs", "them", "then", "there", "these", "they", "this", "to", "was",
    "we", "were", "what", "when", "where", "which", "who", "will", "with",
    "you", "your", "yours", "one",
}
WORD_RE = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*", re.UNICODE)


@dataclass
class Occurrence:
    context: str
    location_percent: float

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class PhraseResult:
    phrase: str
    n: int
    count: int
    occurrences: List[Occurrence]

    def to_dict(self) -> dict:
        return {
            "phrase": self.phrase,
            "n": self.n,
            "count": self.count,
            "occurrences": [item.to_dict() for item in self.occurrences],
        }


def _read_docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            xml_data = archive.read("word/document.xml")
    except (KeyError, zipfile.BadZipFile) as exc:
        raise ValueError("The DOCX file is missing word/document.xml.") from exc
    root = ET.fromstring(xml_data)
    namespace = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    paragraphs: List[str] = []
    for paragraph in root.iter(namespace + "p"):
        paragraphs.append("".join(
            element.text or ""
            for element in paragraph.iter(namespace + "t")
        ))
    return "\n".join(paragraphs)


def _basic_rtf_strip(text: str) -> str:
    text = re.sub(r"\\'[0-9a-fA-F]{2}", "", text)
    text = re.sub(r"\\(?:par|line)\b", "\n", text)
    text = re.sub(r"\\[a-zA-Z]+-?\d* ?", "", text)
    text = text.replace("{", "").replace("}", "")
    return text


def extract_text(path_or_bytes: Any, filename: str) -> str:
    """Extract manuscript text, using optional dependencies only when needed."""
    suffix = Path(filename).suffix.lower()
    if isinstance(path_or_bytes, (str, Path)):
        path = Path(path_or_bytes)
        data = path.read_bytes()
    else:
        data = bytes(path_or_bytes)
    if suffix in {".txt", ".md"}:
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            return data.decode("latin-1")
    if suffix == ".docx":
        return _read_docx(data)
    if suffix == ".pdf":
        try:
            from pdfminer.high_level import extract_text as pdf_extract
        except ImportError as exc:
            raise RuntimeError(
                "PDF support needs pdfminer.six. Run install.sh (or "
                "'python3 -m pip install pdfminer.six') and try again."
            ) from exc
        if isinstance(path_or_bytes, (str, Path)):
            return pdf_extract(str(path_or_bytes))
        return pdf_extract(io.BytesIO(data))
    if suffix == ".rtf":
        try:
            from striprtf.striprtf import rtf_to_text
        except ImportError:
            return _basic_rtf_strip(data.decode("utf-8", errors="replace"))
        return rtf_to_text(data.decode("utf-8", errors="replace"))
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def _sentences(paragraph: str, paragraph_start: int) -> Iterable[Tuple[str, int]]:
    """Yield sentence text and its offset, without crossing paragraph breaks."""
    start = 0
    for match in re.finditer(r"[.!?]+(?=\s|[\"'”’»)]|$)", paragraph):
        end = match.end()
        if paragraph[start:end].strip():
            leading = len(paragraph[start:end]) - len(paragraph[start:end].lstrip())
            yield paragraph[start:end].strip(), paragraph_start + start + leading
        start = end
    if paragraph[start:].strip():
        leading = len(paragraph[start:]) - len(paragraph[start:].lstrip())
        yield paragraph[start:].strip(), paragraph_start + start + leading


def _context(text: str, start: int, end: int, radius: int = 30) -> str:
    left = max(0, start - radius)
    right = min(len(text), end + radius)
    snippet = text[left:right].replace("\n", " ").strip()
    return ("…" if left else "") + snippet + ("…" if right < len(text) else "")


def analyze(
    text: str,
    ns: Sequence[int] = (3, 4, 5, 6),
    min_count: int = 2,
    ignore_all_stopword_phrases: bool = False,
    collapse_subphrases: bool = False,
) -> List[PhraseResult]:
    """Find repeated n-grams while respecting sentence and paragraph boundaries."""
    requested = sorted({int(n) for n in ns if int(n) > 0})
    total_words = max(1, len(WORD_RE.findall(text)))
    entries: dict[Tuple[str, ...], dict] = {}
    running_word = 0
    paragraph_start = 0
    for paragraph in text.splitlines(keepends=True):
        content = paragraph.rstrip("\r\n")
        for sentence, offset in _sentences(content, paragraph_start):
            tokens = list(WORD_RE.finditer(sentence))
            for n in requested:
                for index in range(0, len(tokens) - n + 1):
                    token_group = tokens[index:index + n]
                    normalized = tuple(m.group(0).lower().replace("’", "'") for m in token_group)
                    if ignore_all_stopword_phrases and all(word in STOPWORDS for word in normalized):
                        continue
                    start = offset + token_group[0].start()
                    end = offset + token_group[-1].end()
                    entry = entries.setdefault(normalized, {
                        "phrase": " ".join(m.group(0) for m in token_group),
                        "norm": normalized,
                        "n": n,
                        "spans": [],
                    })
                    entry["spans"].append((start, end, running_word + index))
            running_word += len(tokens)
        paragraph_start += len(paragraph)

    kept_entries = [
        (norm, entry)
        for norm, entry in entries.items()
        if len(entry["spans"]) >= min_count
    ]

    if collapse_subphrases:
        kept_entries = _collapse_subphrases(kept_entries)

    results: List[PhraseResult] = []
    for _, entry in kept_entries:
        spans = entry["spans"]
        occurrences = [
            Occurrence(
                _context(text, start, end),
                round((word_index / max(1, total_words - 1)) * 100, 1),
            )
            for start, end, word_index in spans
        ]
        results.append(PhraseResult(entry["phrase"], entry["n"], len(spans), occurrences))
    return sorted(results, key=lambda item: (-item.count, -item.n, item.phrase.lower()))


def _is_contiguous_sub(short: Tuple[str, ...], long_: Tuple[str, ...]) -> bool:
    span = len(short)
    return any(long_[i:i + span] == short for i in range(len(long_) - span + 1))


def _collapse_subphrases(kept_entries):
    """Drop a phrase that only ever appears inside a longer, equally frequent one."""
    survivors = []
    for norm, entry in kept_entries:
        spans = entry["spans"]
        drop = False
        for longer_norm, longer in kept_entries:
            if len(longer_norm) <= len(norm) or len(longer["spans"]) != len(spans):
                continue
            if not _is_contiguous_sub(norm, longer_norm):
                continue
            if all(
                any(ls <= ss and se <= le for ls, le, _ in longer["spans"])
                for ss, se, _ in spans
            ):
                drop = True
                break
        if not drop:
            survivors.append((norm, entry))
    return survivors
