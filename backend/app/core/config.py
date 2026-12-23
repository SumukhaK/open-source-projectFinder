import re
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

# Content-format bounds; changes require a new archive chunker version.
ARCHIVE_README_MAX_BYTES = 256 * 1024
ARCHIVE_PARSE_MAX_CHARS = 64 * 1024
ARCHIVE_METADATA_MAX_BYTES = 16 * 1024
ARCHIVE_CHUNK_TOKENS = 400
ARCHIVE_MAX_CHUNKS = 8
ARCHIVE_TITLE_TOKENS = 64
ARCHIVE_TOKEN_PROBE_CHARS = 8192
ARCHIVE_MARKDOWN_MAX_NESTING = 20
# Defensive storage bound; acquisition and preparation already enforce smaller limits.
ARCHIVE_CONTENT_MAX_BYTES = 1024 * 1024
# Restart reconciliation is bounded; each document retires at most ARCHIVE_MAX_CHUNKS.
ARCHIVE_RECONCILE_DOCUMENTS = 100
ARCHIVE_LEASE_SECONDS = 300
ARCHIVE_LEASE_MAX_SECONDS = 3600
ARCHIVE_VISIBILITY_CACHE_SIZE = 1000
# D1: the archive keeps at most this many repositories (backfill and refresh).
ARCHIVE_BACKFILL_CAP = 1000
ARCHIVE_SEARCH_MAX_BYTES = 2 * 1024 * 1024
ARCHIVE_BACKFILL_LICENSES = (
    "MIT",
    "Apache-2.0",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "ISC",
    "0BSD",
    "Unlicense",
    "CC0-1.0",
)

MILVUS_MAX_TOP_K = 1000
MILVUS_TEXT_BYTES = {
    "chunk_id": 64,
    "revision": 64,
    "model_revision": 40,
    "generation": 64,
    "language": 128,
    "license": 128,
    "section": 512,
    "snippet": 2048,
}


class LlmProfile(BaseModel):
    """One OpenAI-compatible model profile; no code path names a model."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    provider: Literal["ollama", "workers_ai"]
    base_url: str = Field(min_length=1, max_length=500)
    model: str = Field(min_length=1, max_length=200)
    # Environment variable that holds the server-side key; None means no key.
    api_key_env: str | None = Field(default=None, min_length=1, max_length=100)
    connect_timeout: float = Field(default=5, gt=0, le=30)
    first_token_timeout: float = Field(default=10, gt=0, le=60)
    total_timeout: float = Field(default=30, gt=0, le=120)
    max_output_tokens: int = Field(default=512, ge=1, le=8192)
    temperature: float = Field(default=0.2, ge=0, le=2)
    context_limit: int = Field(default=8192, ge=512, le=200000)
    streaming: bool = True

    @field_validator("base_url")
    @classmethod
    def http_base_url(cls, value):
        parsed = urlsplit(value.replace("{account_id}", "account"))
        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("LLM base URL must be an http(s) URL")
        return value.rstrip("/")

    @model_validator(mode="after")
    def ordered_timeouts(self):
        if self.first_token_timeout > self.total_timeout:
            raise ValueError("LLM first-token timeout must not exceed total timeout")
        return self


def _default_llm_profiles():
    return {
        "ollama": LlmProfile(
            provider="ollama",
            base_url="http://127.0.0.1:11434/v1",
            model="qwen2.5:7b-instruct",
            connect_timeout=10,
            # A cold local model load can take a minute on the shared GPU.
            first_token_timeout=60,
            total_timeout=120,
        ),
        "workers_ai": LlmProfile(
            provider="workers_ai",
            base_url=(
                "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1"
            ),
            model="@cf/mistral/mistral-7b-instruct-v0.1",
            api_key_env="WORKERS_AI_API_TOKEN",
        ),
    }


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    github_client_id: str = ""
    github_client_secret: str = ""
    deepgram_api_key: SecretStr = Field(default=SecretStr(""), repr=False)
    deepgram_model: str = "nova-3"
    deepgram_tts_model: str = Field(
        default="aura-2-thalia-en",
        min_length=1,
        max_length=100,
        pattern=r"^[a-zA-Z0-9-]+$",
    )
    speech_deadline: float = Field(default=30, gt=0, le=120)
    speech_max_bytes: int = Field(default=4 * 1024 * 1024, ge=1, le=16 * 1024 * 1024)
    speech_max_chars: int = Field(default=2000, ge=1, le=2000)
    speech_max_concurrent: int = Field(default=1, ge=1, le=4)
    voice_max_bytes: int = Field(default=4 * 1024 * 1024, ge=44, le=4 * 1024 * 1024)
    voice_max_compressed_bytes: int = Field(default=1024 * 1024, ge=1, le=1024 * 1024)
    voice_max_seconds: float = Field(default=30, gt=0, le=30)
    voice_timeout: float = Field(default=15, gt=0, le=30)
    voice_max_concurrent: int = Field(default=2, ge=1, le=4)
    github_callback_url: str = "http://localhost:8000/auth/github/callback"
    token_encryption_key: str = ""
    database_path: str = "./data/auth.sqlite3"
    archive_database_path: Path = Path("./data/archive/catalogue.sqlite3")
    archive_content_path: Path = Path("./data/archive/content")
    archive_busy_timeout_ms: int = Field(default=5000, ge=1, le=30000)
    archive_visibility_ttl_seconds: int = Field(default=900, ge=1, le=900)
    archive_github_token: str = ""
    # The API's own read-only public-metadata token (T30 U12), so serving
    # traffic does not spend the archive worker's GitHub rate limit.
    api_github_token: SecretStr = Field(default=SecretStr(""), repr=False)
    archive_github_api_url: str = "https://api.github.com"
    archive_github_timeout: float = Field(default=10, gt=0, le=30)
    archive_github_attempts: int = Field(default=3, ge=1, le=5)
    archive_github_max_redirects: int = Field(default=3, ge=0, le=5)
    archive_github_metadata_bytes: int = Field(default=524288, ge=1024, le=2097152)
    archive_github_readme_bytes: int = Field(default=262144, ge=1024, le=1048576)
    archive_github_retry_max_wait: float = Field(default=5, gt=0, le=60)
    # No built-in licence list: policy approval is outstanding, so an empty
    # allowlist refuses every repository instead of guessing.
    archive_license_allowlist: list[str] = Field(default_factory=list)
    archive_min_free_bytes: int = Field(default=2 * 1024**3, ge=0)
    archive_backfill_queue_limit: int = Field(default=100, ge=1, le=1000)
    archive_backfill_partition_limit: int = Field(default=2048, ge=1, le=4096)
    archive_backfill_byte_limit: int = Field(
        default=512 * 1024**2, ge=1, le=2 * 1024**3
    )
    # T21 backups (D5/D6): restic to an owner-provided, already-initialised
    # repository on an external drive. Only paths live here; restic reads the
    # password file itself and the application never opens it.
    archive_backup_repository: str = ""
    archive_backup_password_file: str = ""
    archive_backup_restic: str = "restic"
    # T23 scheduled jobs: fixed argument lists (no shell) that bring the local
    # Docker/Milvus stack up for steps that need it and down again afterwards.
    archive_schedule_docker_start: list[str] = Field(default_factory=list)
    archive_schedule_docker_stop: list[str] = Field(default_factory=list)
    archive_schedule_docker_status: list[str] = Field(default_factory=list)
    archive_schedule_milvus_up: list[str] = Field(default_factory=list)
    archive_schedule_milvus_down: list[str] = Field(default_factory=list)
    archive_schedule_milvus_ready_seconds: int = Field(default=300, ge=10, le=1800)
    # HD1: a hosted API keeps its auth DB in a private Hugging Face dataset.
    # Empty repo turns the sync off (the laptop default).
    state_sync_repo: str = ""
    state_sync_token: SecretStr = Field(default=SecretStr(""), repr=False)
    state_sync_interval_seconds: int = Field(default=300, ge=60, le=3600)
    milvus_uri: str = "http://127.0.0.1:19530"
    milvus_token: SecretStr = Field(default=SecretStr(""), repr=False)
    # zilliz: managed Zilliz Cloud (HD2); AUTOINDEX, no pinned server version.
    milvus_profile: Literal["cpu", "gpu", "zilliz"] = "gpu"
    milvus_collection: str = Field(
        default="repo_chunks_e5small_v1",
        pattern=r"^[A-Za-z_][A-Za-z0-9_]{0,254}$",
    )
    milvus_timeout: float = Field(default=10, gt=0, le=30)
    milvus_build_timeout: float = Field(default=120, gt=0, le=120)
    milvus_batch_size: int = Field(default=64, ge=1, le=64)
    hybrid_search_budget: float = Field(default=8, gt=0, le=30)
    hybrid_search_max_workers: int = Field(default=8, ge=1, le=32)
    hybrid_search_max_outstanding: int = Field(default=16, ge=1, le=64)
    hybrid_search_max_concurrent: int = Field(default=4, ge=1, le=32)
    hybrid_search_admission_timeout: float = Field(default=0.25, ge=0, le=5)
    hybrid_archive_initial_limit: int = Field(default=200, ge=1, le=MILVUS_MAX_TOP_K)
    hybrid_archive_max_limit: int = Field(
        default=MILVUS_MAX_TOP_K, ge=1, le=MILVUS_MAX_TOP_K
    )
    hybrid_archive_target_repositories: int = Field(default=100, ge=1, le=100)
    # T14 fused snapshots are process-local; the key signs opaque cursors only.
    # An empty key refuses pager construction (fail closed) until configured.
    hybrid_cursor_signing_key: SecretStr = Field(default=SecretStr(""), repr=False)
    hybrid_cursor_ttl_seconds: int = Field(default=300, ge=1, le=300)
    hybrid_cursor_cache_size: int = Field(default=256, ge=1, le=4096)
    hybrid_cursor_cache_per_account: int = Field(default=8, ge=1, le=64)
    hybrid_snapshot_max_candidates: int = Field(default=200, ge=1, le=200)
    # A request waits only briefly for the first lazy build; the build keeps
    # running in its worker thread and the route returns a retryable 503.
    hybrid_build_wait_seconds: float = Field(default=1.0, gt=0, le=5)
    # Failed builds are cached briefly so Milvus/archive outages do not reload
    # the embedding model on every request.
    hybrid_build_retry_seconds: float = Field(default=30.0, ge=0, le=300)
    allowed_redirects: list[str] = ["reporadar://auth/callback"]
    cors_origins: list[str] = []
    rate_limit: int = Field(default=20, ge=1)
    rate_window: int = Field(default=60, ge=1)
    transaction_ttl: int = Field(default=600, ge=1)
    handoff_ttl: int = Field(default=60, ge=1)
    session_ttl: int = Field(default=28800, ge=1)
    github_timeout: float = Field(default=10, gt=0, le=30)
    github_attempts: int = Field(default=3, ge=1, le=5)
    retry_base_delay: float = Field(default=0.5, gt=0)
    retry_jitter: float = Field(default=0.2, ge=0)
    retry_max_delay: float = Field(default=5, gt=0, le=10)
    max_auth_body: int = Field(default=4096, ge=1024, le=65536)
    discovery_rate_limit: int = Field(default=30, ge=1)
    search_page_size: int = Field(default=20, ge=1, le=50)
    max_github_response: int = Field(default=524288, ge=1024, le=2097152)
    max_github_search_response: int = Field(default=1048576, ge=1024, le=2097152)
    max_readme_chars: int = Field(default=60000, ge=1000)
    max_favourites: int = Field(default=500, ge=1)
    # V0 LLM summaries are opt-in: an empty active profile disables them.
    llm_active_profile: str = ""
    # A summary that has not finished by this deadline is dropped, never waited on.
    summary_deadline: float = Field(default=15, gt=0, le=60)
    summary_max_concurrent: int = Field(default=1, ge=1, le=4)
    llm_profiles: dict[str, LlmProfile] = Field(default_factory=_default_llm_profiles)
    workers_ai_account_id: str = ""
    workers_ai_api_token: SecretStr = Field(default=SecretStr(""), repr=False)

    @field_validator("milvus_uri")
    @classmethod
    def local_milvus_endpoint(cls, value):
        parsed = urlsplit(value)
        if (
            parsed.scheme != "http"
            or parsed.hostname != "127.0.0.1"
            or not parsed.port
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in ("", "/")
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Milvus requires an explicit loopback HTTP endpoint")
        return value

    @field_validator("archive_github_api_url")
    @classmethod
    def archive_github_origin(cls, value):
        parsed = urlsplit(value)
        try:
            port = parsed.port
        except ValueError as error:
            raise ValueError(
                "Archive GitHub API URL must be an https origin"
            ) from error
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or port == 0
            or parsed.path not in ("", "/")
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Archive GitHub API URL must be an https origin")
        host = parsed.hostname.lower()
        if port in (None, 443):
            return f"https://{host}"
        return f"https://{host}:{port}"

    @field_validator("archive_database_path", "archive_content_path", mode="before")
    @classmethod
    def archive_file_paths(cls, value):
        text = str(value)
        if (
            not text.strip()
            or text != text.strip()
            or text == ":memory:"
            or text.startswith("file:")
        ):
            raise ValueError("Archive paths must be ordinary filesystem paths")
        return value

    @field_validator("archive_license_allowlist")
    @classmethod
    def bounded_license_ids(cls, value):
        cleaned = []
        for item in value:
            if not isinstance(item, str):
                raise ValueError("Archive license allowlist must contain SPDX ids")
            item = item.strip()
            if not item or len(item) > 128:
                raise ValueError("Archive license allowlist entries must be bounded")
            cleaned.append(item)
        return cleaned

    @field_validator(
        "archive_schedule_docker_start",
        "archive_schedule_docker_stop",
        "archive_schedule_docker_status",
        "archive_schedule_milvus_up",
        "archive_schedule_milvus_down",
    )
    @classmethod
    def fixed_schedule_commands(cls, value):
        if not value:
            return value
        if len(value) > 32 or any(
            not isinstance(item, str) or not item or len(item) > 512 or "\x00" in item
            for item in value
        ):
            raise ValueError("Schedule commands must be short argument lists")
        if not value[0].startswith("/"):
            raise ValueError(
                "Schedule commands must start with an absolute program path"
            )
        # Never let a scheduled stop delete the Milvus volumes.
        if any(item in ("-v", "--volumes", "--rmi") for item in value):
            raise ValueError("Schedule commands must not remove volumes or images")
        return value

    @model_validator(mode="after")
    def docker_start_needs_status(self):
        if (
            self.archive_schedule_docker_start or self.archive_schedule_docker_stop
        ) and not self.archive_schedule_docker_status:
            raise ValueError("Docker start/stop commands need a Docker status command")
        return self

    @model_validator(mode="after")
    def separate_archive_paths(self):
        auth = Path(self.database_path).expanduser().resolve()
        archive = self.archive_database_path.expanduser().resolve()
        content = self.archive_content_path.expanduser().resolve()
        if not self.archive_database_path.name or archive.is_dir():
            raise ValueError("Archive database path must include a filename")
        if (
            archive == auth
            or archive
            in (Path(str(auth) + suffix) for suffix in ("-wal", "-shm", "-journal"))
            or auth
            in (Path(str(archive) + suffix) for suffix in ("-wal", "-shm", "-journal"))
            or (archive.exists() and auth.exists() and archive.samefile(auth))
            or content == archive
            or content == auth
            or content in archive.parents
            or content in auth.parents
        ):
            raise ValueError(
                "Archive database, content directory and auth database must be separate"
            )
        return self

    @model_validator(mode="after")
    def bounded_hybrid_archive_limits(self):
        if self.hybrid_archive_initial_limit > self.hybrid_archive_max_limit:
            raise ValueError("Hybrid archive initial limit must not exceed max limit")
        return self

    @field_validator("llm_profiles")
    @classmethod
    def bounded_llm_profiles(cls, value):
        if not value:
            raise ValueError("At least one LLM profile is required")
        for name in value:
            if not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", name):
                raise ValueError("LLM profile names must be lowercase identifiers")
        return value

    @model_validator(mode="after")
    def known_active_llm_profile(self):
        if self.llm_active_profile and self.llm_active_profile not in self.llm_profiles:
            raise ValueError("LLM_ACTIVE_PROFILE must name an active LLM profile")
        return self
