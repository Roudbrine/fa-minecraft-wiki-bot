"""Real LLM-backed MediaWiki translation and publishing pipeline."""

from .config import PipelineConfig, validate_gemini_4_plus_model
from .fetcher import FetchedPage, fetch_english_wikitext, strip_blocked_links
from .media_sync import MediaSyncReport, sync_article_media
from .publisher import PipelineStateStore, WikiPublisher, to_arabic_variant
from .qa_gate import QAReport, normalize_persian_wikitext, run_qa_gate
from .ref_manager import RefLockResult, lock_references, restore_references
from .template_mapper import RTL_HELPER_TEMPLATES, TemplateMapResult, ensure_helper_templates, map_templates
from .writer import GeminiSectionWriter, split_into_sections

__all__ = [
    "FetchedPage",
    "GeminiSectionWriter",
    "MediaSyncReport",
    "PipelineConfig",
    "PipelineStateStore",
    "QAReport",
    "RTL_HELPER_TEMPLATES",
    "RefLockResult",
    "TemplateMapResult",
    "WikiPublisher",
    "ensure_helper_templates",
    "fetch_english_wikitext",
    "lock_references",
    "map_templates",
    "normalize_persian_wikitext",
    "restore_references",
    "run_qa_gate",
    "split_into_sections",
    "strip_blocked_links",
    "sync_article_media",
    "to_arabic_variant",
    "validate_gemini_4_plus_model",
]
