import logging
import re
import uuid
from typing import Dict, List, Tuple

import requests

from pkos.database.models import Entry as DbEntry
from pkos.database.models import KhojUser
from pkos.processor.content.text_to_entries import TextToEntries
from pkos.utils.helpers import is_none_or_empty, timer
from pkos.utils.rawconfig import Entry, InstagramContentConfig

logger = logging.getLogger(__name__)


class InstagramToEntries(TextToEntries):
    """Index Instagram posts and reels: metadata (caption, uploader, date) plus
    auto-generated caption transcripts for reels.

    Requires yt-dlp (pip install yt-dlp) to extract public post metadata and
    caption tracks. Login-free extraction works for public posts.
    """

    def __init__(self, config: InstagramContentConfig):
        super().__init__(config)
        self.config = config

    def process(self, files: dict[str, str], user: KhojUser, regenerate: bool = False) -> Tuple[int, int]:
        if is_none_or_empty(self.config.urls):
            logger.warning("No Instagram URLs configured. Skipping Instagram indexing.")
            return 0, 0

        try:
            from yt_dlp import YoutubeDL
        except ImportError as e:
            logger.error(
                "🚨 yt-dlp is required to index Instagram posts. Install it with `pip install yt-dlp`."
            )
            raise e

        current_entries: List[Entry] = []
        ydl_opts = {
            "skip_download": True,
            "quiet": True,
            "no_warnings": True,
            "extract_flat": False,
            "write_auto_subtitles": False,
        }

        for url in self.config.urls:
            try:
                with timer(f"Fetch Instagram post {url}", logger):
                    with YoutubeDL(ydl_opts) as ydl:
                        info = ydl.extract_info(url, download=False)
                    compiled = self._format_instagram_post(info, url)
                    heading = info.get("title") or info.get("id") or url
                    current_entries.append(
                        Entry(
                            raw=compiled,
                            compiled=compiled,
                            heading=heading,
                            file=url,
                            corpus_id=uuid.uuid4(),
                        )
                    )
            except Exception as e:
                logger.error(f"Failed to fetch Instagram post {url}: {e}", exc_info=True)

        with timer(f"Split entries by max token size supported by model", logger):
            current_entries = TextToEntries.split_entries_by_max_tokens(current_entries, max_tokens=256)

        # Identify, mark and merge any new entries with previous entries
        with timer("Identify new or updated entries", logger):
            return self.update_embeddings(
                user,
                current_entries,
                DbEntry.EntryType.INSTAGRAM,
                DbEntry.EntrySource.INSTAGRAM,
                key="compiled",
                logger=logger,
            )

    def _format_instagram_post(self, info: dict, url: str) -> str:
        """Format post metadata and transcript into a markdown-ish compiled entry."""
        title = info.get("title")
        uploader = info.get("uploader") or info.get("channel") or info.get("uploader_id")
        upload_date = info.get("upload_date")
        description = info.get("description")
        duration = info.get("duration")

        sections = []
        if title:
            sections.append(f"# {title}")
        if uploader:
            sections.append(f"By {uploader}")
        if upload_date:
            sections.append(f"Posted on {upload_date}")
        if url:
            sections.append(f"Source: {url}")
        if duration:
            sections.append(f"Duration: {duration} seconds")

        if description:
            sections.append(f"## Caption\n\n{description}")

        transcript = self._get_transcript(info)
        if transcript:
            sections.append(f"## Transcript\n\n{transcript}")

        return "\n\n".join(sections)

    def _get_transcript(self, info: dict) -> str:
        """Fetch and clean the auto-generated caption track, if available."""
        automatic_captions: Dict[str, List[dict]] = info.get("automatic_captions") or {}
        if not automatic_captions:
            return None

        # Prefer English captions, fall back to any available language
        captions = automatic_captions.get("en") or next(iter(automatic_captions.values()), None)
        if not captions:
            return None

        vtt_url = None
        for caption in captions:
            # Prefer VTT formats which are plain text; skip protobuf/binary formats
            if caption.get("ext") == "vtt":
                vtt_url = caption.get("url")
                break
        if not vtt_url:
            return None

        try:
            response = requests.get(vtt_url, timeout=30)
            response.raise_for_status()
            return self._clean_vtt(response.text)
        except Exception as e:
            logger.warning(f"Failed to fetch Instagram caption transcript: {e}")
            return None

    @staticmethod
    def _clean_vtt(vtt_text: str) -> str:
        """Strip WebVTT timestamps and markup, leaving clean transcript text."""
        # Remove cue timestamps (00:00:00.000 --> 00:00:01.000 or 0:00:00.000)
        vtt_text = re.sub(r"\d{1,2}:\d{2}:\d{2}\.\d{3}\s*-->\s*\d{1,2}:\d{2}:\d{2}\.\d{3}.*", "", vtt_text)
        # Remove HTML-ish tags like <c> </c> <00:00:00.000>
        vtt_text = re.sub(r"<[^>]+>", "", vtt_text)
        # Remove WEBVTT header and remaining empty lines
        lines = [line.strip() for line in vtt_text.splitlines() if line.strip() and "WEBVTT" not in line]
        return " ".join(lines)
