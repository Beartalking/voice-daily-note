#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Configuration constants, CLI argument parsing, and directory setup."""

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv

# ── Directory Structure ──────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent

# Load .env file from project root
load_dotenv(BASE_DIR / ".env")
# Audio drop zone for the /capture command: drop recorder files here, run /capture,
# they get transcribed then cleared (moved to archive/, auto-deleted after retention).
RECORDING_DIR = Path("/Users/bearliu/Desktop/capture")
TRANSCRIPTS_DIR = BASE_DIR / "transcripts"
OUTPUT_DIR = Path(os.environ.get("OUTPUT_DIR", str(BASE_DIR / "output")))
ARCHIVE_DIR = BASE_DIR / "archive"
SHARING_INPUT_DIR = BASE_DIR / "sharing_input"
SHARING_OUTPUT_DIR = BASE_DIR / "sharing_output"
VAULT_SHARED_POSTS_DIR = Path(
    "/Users/bearliu/Library/Mobile Documents/iCloud~md~obsidian/Documents/Bear Vault/Shared posts"
)
CONTENT_VAULT_MANUAL_DIR = Path(
    "/Users/bearliu/Library/Mobile Documents/iCloud~md~obsidian/Documents/Bear Content Vault/Social Posts/drafts/manual"
)

# ── Text Inbox ──────────────────────────────────────────────────────
TEXT_INBOX_DIR = Path(
    os.environ.get(
        "TEXT_INBOX_DIR",
        # Obsidian iCloud container (launchd-readable). The legacy CloudDocs
        # path com~apple~CloudDocs/... is a TCC zone launchd can't read (EDEADLK).
        "/Users/bearliu/Library/Mobile Documents/iCloud~md~obsidian/Documents/Bear Vault/_inbox/text",
    )
)
TEXT_INBOX_LEDGER = BASE_DIR / ".text_inbox_ledger.json"

# ── Personal glossary（单一真源，2026-11-30 起 refine 每次读）──────────
# Bear 口语专名表（zero → Xero 等）。speaking / 字幕 / 日记 refine 共用这一张，
# 别在代码里另写术语表。launchd 能读 Obsidian iCloud 容器（同 TEXT_INBOX_DIR）。
PERSONAL_GLOSSARY_PATH = Path(
    os.environ.get(
        "PERSONAL_GLOSSARY_PATH",
        "/Users/bearliu/Library/Mobile Documents/iCloud~md~obsidian/Documents/Bear Vault/31_Speaking/个人语境.md",
    )
)
# Lives next to the ledger on local disk, not in the iCloud inbox: flock on a
# synced path is unreliable, and the lock only needs to be seen by processes on
# this machine.
TEXT_INBOX_LOCK = BASE_DIR / ".text_inbox.lock"

# Pipeline A (audio) lock. launchd runs pipeline.py daily at 09:00 and 21:00 and Bear still
# runs /capture by hand; both read and write .refined_ledger.json, so the two
# must never interleave. Local disk, same reasoning as TEXT_INBOX_LOCK.
PIPELINE_LOCK = BASE_DIR / ".pipeline.lock"

# ── Plaud sync ───────────────────────────────────────────────────────
# Solo dictation (no transcript in Plaud) lands in RECORDING_DIR for pipeline A;
# conversations (Plaud transcript exists) go straight to the meetings folder.
PLAUD_MEETINGS_DIR = Path(
    "/Users/bearliu/Library/Mobile Documents/iCloud~md~obsidian/Documents/Bear Vault/23_Meetings"
)
PLAUD_LEDGER = BASE_DIR / ".plaud_sync_ledger.json"
PLAUD_LOCK = BASE_DIR / ".plaud_sync.lock"
PLAUD_LOOKBACK_DAYS = 14  # covers days the Mac was off when launchd fired
# A recording is held until it ended this long ago: time to tap "transcribe" in the
# Plaud app for a conversation. Optional since 2026-10-27, see the next setting.
PLAUD_MIN_AGE_HOURS = 2
# No Plaud transcript and at least this long -> a conversation transcribed locally
# into 23_Meetings, not dictation. Bear 2026-10-27: Plaud's free plan has 300 min a
# month, so don't rely on tapping "transcribe"; and a long conversation in the
# diary path makes refine time out and stalls the whole day (10-23 Bernadett).
PLAUD_LOCAL_MEETING_MINUTES = 10

# ── Transcription ────────────────────────────────────────────────────
BUZZ_CLI = "/Applications/Buzz.app/Contents/MacOS/Buzz"
WHISPER_MODEL_SIZE = "medium"
TRANSCRIBE_LANGUAGE = None  # Auto-detect: handles mixed Chinese/English recordings
AUDIO_EXTENSIONS = {".wav", ".m4a", ".mp3"}
BUZZ_TIMEOUT = 120  # 2 minutes per file; falls back to Whisper on timeout

# ── Claude API ───────────────────────────────────────────────────────
CLAUDE_MODEL = "claude-sonnet-5-5"  # 2026-12-02: sonnet-4-5-20250929 retired 2026-11-30
ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_API_VERSION = "2023-06-01"
MIN_MAX_TOKENS = 8192
TOKEN_MULTIPLIER = 3.0  # 2026-12-02: sonnet-5-5 用到约 2 token/汉字，1.2 倍把 12-01 的日记截断了
MAX_RETRIES = 3
RETRY_BASE_DELAY = 2  # seconds

# ── Archive Retention ────────────────────────────────────────────────
ARCHIVE_RETENTION_DAYS = 7  # delete archived audio older than this many days

# ── Quality Check ────────────────────────────────────────────────────
MAX_CHAR_SHRINK_RATIO = 0.15  # warn if refined text shrinks more than 15%


def get_api_key() -> str:
    """Get Anthropic API key from environment."""
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        raise SystemExit(
            "ERROR: ANTHROPIC_API_KEY environment variable not set.\n"
            "Export it before running the refine step:\n"
            "  export ANTHROPIC_API_KEY='sk-ant-...'"
        )
    return key


def ensure_dirs():
    """Create required directories if they don't exist."""
    for d in (RECORDING_DIR, TRANSCRIPTS_DIR, OUTPUT_DIR, ARCHIVE_DIR):
        d.mkdir(parents=True, exist_ok=True)


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Voice Daily Note: automated transcription & refinement pipeline"
    )
    parser.add_argument(
        "--step",
        choices=["transcribe", "refine"],
        default=None,
        help="Run only a specific step (default: run full pipeline)",
    )
    parser.add_argument(
        "--engine",
        choices=["buzz", "whisper"],
        default="buzz",
        help="Transcription engine (default: buzz, falls back to whisper automatically)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force re-processing even if output files already exist",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview what would be processed without actually running",
    )
    parser.add_argument(
        "--no-archive",
        action="store_true",
        help="Skip archiving audio files after processing",
    )
    return parser.parse_args()
