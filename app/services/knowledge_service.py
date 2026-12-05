from functools import lru_cache
import hashlib
import logging
from pathlib import Path

from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.schemas.resume_schema import Resume
from app.services.resume_format import parse_resume_structured
from app.services.resume_parse import extract_resume

logger = logging.getLogger(__name__)

_SUPPORTED_KNOWLEDGE_EXTS = {".md", ".txt", ".json"}


class KnowledgeBundle(BaseModel):
    """Cached raw and structured candidate knowledge."""

    raw_resume: str
    structured_resume: Resume
    structured_resume_json: str
    supplementary_knowledge: str = ""


class _DiskResumeCache(BaseModel):
    raw_resume: str
    structured_resume: Resume


def _hash_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_supplementary_knowledge(knowledge_dir: Path) -> tuple[str, str]:
    """Load optional markdown/text/json notes from `knowledge_dir` and compute a signature."""
    if not knowledge_dir.exists() or not knowledge_dir.is_dir():
        return "", ""

    sections: list[str] = []
    sig_parts: list[str] = []
    for file_path in sorted(knowledge_dir.iterdir()):
        if not file_path.is_file() or file_path.suffix.lower() not in _SUPPORTED_KNOWLEDGE_EXTS:
            continue
        content = file_path.read_text(encoding="utf-8").strip()
        if not content:
            continue
        stat = file_path.stat()
        sig_parts.append(f"{file_path.name}:{stat.st_mtime_ns}:{stat.st_size}")
        sections.append(f"### {file_path.stem}\n{content}")

    return "\n\n".join(sections), "|".join(sig_parts)


def _read_disk_cache(cache_file: Path) -> _DiskResumeCache | None:
    if not cache_file.exists():
        return None
    try:
        return _DiskResumeCache.model_validate_json(cache_file.read_text(encoding="utf-8"))
    except (OSError, ValidationError) as exc:
        logger.warning("Ignoring invalid resume cache %s: %s", cache_file, exc)
        return None


def _write_disk_cache(cache_file: Path, raw_resume: str, structured: Resume) -> None:
    try:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        payload = _DiskResumeCache(raw_resume=raw_resume, structured_resume=structured)
        cache_file.write_text(payload.model_dump_json(indent=2), encoding="utf-8")
    except OSError as exc:
        logger.warning("Failed to write resume cache %s: %s", cache_file, exc)


@lru_cache(maxsize=4)
def _load_bundle_cached(
    resolved_resume: str,
    mtime_ns: int,
    knowledge_dir_str: str,
    knowledge_sig: str,
    cache_dir_str: str,
    use_disk_cache: bool,
) -> KnowledgeBundle:
    del mtime_ns, knowledge_sig  # Used as cache-invalidation keys.
    target_path = Path(resolved_resume)
    digest = _hash_file(target_path)
    cache_file = Path(cache_dir_str) / f"resume_{digest[:16]}.json"

    cached = _read_disk_cache(cache_file) if use_disk_cache else None
    if cached is not None:
        raw_resume = cached.raw_resume
        structured = cached.structured_resume
    else:
        raw_resume = extract_resume(target_path)
        structured = parse_resume_structured(raw_resume)
        if use_disk_cache:
            _write_disk_cache(cache_file, raw_resume, structured)

    supplementary, _ = _load_supplementary_knowledge(Path(knowledge_dir_str))
    return KnowledgeBundle(
        raw_resume=raw_resume,
        structured_resume=structured,
        structured_resume_json=structured.model_dump_json(indent=2),
        supplementary_knowledge=supplementary,
    )


def get_knowledge_bundle(
    resume_path: Path | None = None,
    *,
    use_disk_cache: bool = True,
) -> KnowledgeBundle:
    """Load, structure, and cache the candidate resume and supplementary knowledge."""
    settings = get_settings()
    target_path = (resume_path or settings.resume_path).resolve()
    if not target_path.exists() or not target_path.is_file():
        raise FileNotFoundError(
            f"Resume file not found at '{target_path}'. "
            "Place the PDF/DOCX resume in data/ or set RESUME_PATH."
        )

    mtime_ns = target_path.stat().st_mtime_ns
    _, knowledge_sig = _load_supplementary_knowledge(settings.knowledge_dir)
    return _load_bundle_cached(
        str(target_path),
        mtime_ns,
        str(settings.knowledge_dir.resolve()),
        knowledge_sig,
        str(settings.cache_dir.resolve()),
        use_disk_cache,
    )


def clear_knowledge_cache() -> None:
    """Clear in-memory resume knowledge cache (useful for tests or resume reloads)."""
    _load_bundle_cached.cache_clear()


def get_resume_json(resume_path: Path | None = None) -> tuple[str, str]:
    """Return `(raw_resume_text, structured_resume_json_str)` for the configured resume."""
    bundle = get_knowledge_bundle(resume_path=resume_path)
    return (bundle.raw_resume, bundle.structured_resume_json)
