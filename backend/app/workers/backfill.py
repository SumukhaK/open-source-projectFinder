"""T18's deliberately serial, resumable 1,000-repository backfill worker."""

from __future__ import annotations

import json
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import ARCHIVE_BACKFILL_CAP
from app.integrations.archive_github import (
    ArchiveAuthenticationError,
    ArchiveForbidden,
    ArchiveProtocolError,
    ArchiveRateLimited,
    ArchiveRequestError,
    ArchiveUnavailable,
    BlobIdentityMismatch,
    BlobNotFound,
    RepositoryIdentityMismatch,
    RepositoryNotFound,
    RepositoryNotPublic,
)
from app.services.archive_partitions import needs_split, plan_root, split_partition
from app.services.archive_runs import LeaseLost, RunStore
from app.workers.archive import IneligibleRepository, IngestError, ingest_one

_PERIOD = datetime(1970, 1, 1, tzinfo=timezone.utc)
# Upper bound on repositories examined (admitted) by one backfill run. About
# one candidate in five passes the D2 licence allowlist, so reaching the D1
# 1,000-repository cap needs roughly 5,000 examined candidates.
EXAMINE_LIMIT = 5000


class Backfill:
    """One manual pilot is identified by a stable due period and resumes in place."""

    def __init__(self, runtime, *, clock, disk_free=None, checkpoint=None):
        self.runtime = runtime
        self.clock = clock
        self.disk_free = disk_free or self._free_disk
        self.checkpoint = checkpoint or (lambda stage: None)
        self.store = RunStore(runtime.connect, clock=clock)
        self.requests = {"search": 0, "rest": 0}
        self.bytes = 0
        self._run_id = None
        self._stop = None
        self._retry_at = None
        self._cap = self._examine = None

    def _free_disk(self):
        return min(
            shutil.disk_usage(self.runtime.settings.archive_database_path.parent).free,
            shutil.disk_usage(self.runtime.content.root).free,
        )

    def run(self, *, cap, examine=None):
        """``cap`` bounds kept repositories (D1); ``examine`` bounds admissions.

        ``examine`` defaults to ``cap``, which is the original pilot behaviour.
        A larger value lets licence and policy skips be replaced by further
        candidates until ``cap`` repositories are kept.
        """
        if type(cap) is not int or not 1 <= cap <= ARCHIVE_BACKFILL_CAP:
            raise ValueError(
                f"--cap must be an integer from 1 through {ARCHIVE_BACKFILL_CAP}"
            )
        examine = cap if examine is None else examine
        if type(examine) is not int or not cap <= examine <= EXAMINE_LIMIT:
            raise ValueError(
                f"--examine must be an integer from --cap through {EXAMINE_LIMIT}"
            )
        self._cap, self._examine = cap, examine
        run_id = self.store.create_run("backfill", _PERIOD)
        self._run_id, self._stop, self._retry_at = run_id, None, None
        state = self._state(run_id)
        self.bytes = int(state.get("bytes") or 0)
        saved = state.get("requests") or {}
        self.requests = {
            "search": int(saved.get("search") or 0),
            "rest": int(saved.get("rest") or 0),
        }
        retry_at = state.get("retry_at")
        if retry_at and retry_at > self.clock():
            return self._summary(run_id, "rate_limit", retry_at)
        if retry_at:
            self._save_state(run_id, {"retry_at": None})
        if self.bytes > self.runtime.settings.archive_backfill_byte_limit:
            return self._summary(run_id, "bytes", None)
        lease = self.store.claim(run_id, uuid.uuid4().hex)
        reader, self.runtime.reader.observer = self.runtime.reader, self
        try:
            self._ensure_root(run_id, lease)
            while not self._stop:
                task = self._next_task(run_id)
                if task is None:
                    if self._finish_completed_parents(run_id, lease):
                        continue
                    break
                self._page(run_id, lease, task, cap)
            if not self._stop and (
                self._pending(run_id) or self._unresolved_repos(run_id)
            ):
                self._stop = "incomplete"
            self.store.release(lease, completed=not self._stop)
            return self._summary(run_id, self._stop or "finished", self._retry_at)
        except ArchiveAuthenticationError:
            self._stop = "credential"
            self.store.release(lease)
            return self._summary(run_id, "credential", None)
        except (ArchiveRateLimited, ArchiveUnavailable) as error:
            if self._stop:
                self.store.release(lease)
                return self._summary(run_id, self._stop, self._retry_at)
            retry = error.retry_at.timestamp() if error.retry_at else self.clock() + 60
            self._defer(lease, self._current_key, retry)
            return self._summary(run_id, "rate_limit", retry)
        finally:
            reader.observer = None

    # The reader calls these around every actual HTTP request.  They deliberately
    # use server headers, never guessed quotas, and preserve independent buckets.
    def before_request(self, path):
        if self._stop:
            raise ArchiveUnavailable("backfill budget reached")
        self.store.heartbeat(self._lease)
        if self.disk_free() < self.runtime.settings.archive_min_free_bytes:
            self._stop = "disk"
            raise ArchiveUnavailable("disk bound reached")
        bucket = "search" if path == "/search/repositories" else "rest"
        self.requests[bucket] += 1

    def after_response(self, response):
        self.bytes += response.encoded_bytes
        state = {"bytes": self.bytes, "requests": dict(self.requests)}
        if self.bytes > self.runtime.settings.archive_backfill_byte_limit:
            self._stop = "bytes"
        remaining = response.headers.get("x-ratelimit-remaining")
        limit = response.headers.get("x-ratelimit-limit")
        reset = response.headers.get("x-ratelimit-reset")
        if remaining is not None and limit is not None:
            try:
                low = int(remaining) <= max(1, int(limit) // 5)
                retry_at = float(reset) if reset is not None else self.clock() + 60
                if not retry_at > self.clock():
                    retry_at = self.clock() + 60
            except (TypeError, ValueError):
                # Unknown quota state is treated as exhausted, not as success.
                low, retry_at = True, self.clock() + 60
            if low:
                self._stop = "quota"
                self._retry_at = retry_at
                state["retry_at"] = retry_at
        self._save_state(self._run_id, state)

    def _ensure_root(self, run_id, lease):
        with self.runtime.connect() as db:
            exists = db.execute(
                "SELECT 1 FROM archive_partitions WHERE run_id=?", (run_id,)
            ).fetchone()
        if not exists:
            self.store.add_partition(
                lease, plan_root(datetime.fromtimestamp(self.clock(), timezone.utc))
            )

    def _next_task(self, run_id):
        with self.runtime.connect() as db:
            row = db.execute(
                "SELECT p.partition_key,p.record,t.page,t.stage FROM archive_partitions p "
                "JOIN archive_tasks t USING(run_id,partition_key) "
                "WHERE p.run_id=? AND p.state='pending' AND (t.retry_at IS NULL OR t.retry_at<=?) "
                "AND t.stage NOT IN ('split','unresolved') ORDER BY p.partition_key LIMIT 1",
                (run_id, self.clock()),
            ).fetchone()
        if row is None:
            return None
        from app.services.archive_partitions import DiscoveryPartition

        return (
            row["partition_key"],
            DiscoveryPartition.from_record(json.loads(row["record"])),
            row["page"],
        )

    def _page(self, run_id, lease, task, cap):
        key, partition, page = task
        self._lease, self._current_key = lease, key
        if self.disk_free() < self.runtime.settings.archive_min_free_bytes:
            self._stop = "disk"
            return
        result = self.runtime.reader.search_repositories(partition.query, page=page)
        record = {
            "query": partition.query,
            "total_count": result.total_count,
            "incomplete_results": result.incomplete,
            "pages_read": page,
            "ids_returned": list(result.ids),
            "decision": "page",
        }
        with self.runtime.connect(write=True) as db:
            db.execute(
                "INSERT OR REPLACE INTO archive_backfill_pages VALUES(?,?,?,?)",
                (run_id, key, page, json.dumps(record, sort_keys=True)),
            )
        self.checkpoint("page_saved")
        if needs_split(result.total_count, result.incomplete):
            split = split_partition(
                partition,
                reported_count=result.total_count,
                incomplete=result.incomplete,
            )
            record["decision"] = split.reason or "split"
            self._replace_page(run_id, key, page, record)
            if split.unresolved:
                self.store.checkpoint(lease, key, page=page, stage="unresolved")
                self._stop = "partition"
                return
            if (
                self._partition_count(run_id) + len(split.children)
                > self.runtime.settings.archive_backfill_partition_limit
            ):
                record["decision"] = "unresolved"
                self._replace_page(run_id, key, page, record)
                self.store.checkpoint(lease, key, page=page, stage="unresolved")
                self._stop = "partition"
                return
            self.store.add_split(lease, split)
            self.store.checkpoint(lease, key, page=page, stage="split")
            return
        if len(result.ids) > self.runtime.settings.archive_backfill_queue_limit:
            self._stop = "queue"
            return
        for repo_id in result.ids:
            existing = self._repo_status(run_id, repo_id)
            if existing is None and self._kept_or_pending(run_id) >= cap:
                self._stop = "cap"
                return
            if existing is None and self._admitted(run_id) >= self._examine:
                # With the default examine == cap this is the original cap stop.
                self._stop = "cap" if self._examine == cap else "examine"
                return
            if not self._claim_repo(run_id, repo_id):
                continue
            self._ingest(run_id, lease, repo_id)
            if self._stop:
                return
        done = len(result.ids) < 100 or page >= 10 or page * 100 >= result.total_count
        self.store.checkpoint(
            lease, key, page=min(10, page + 1), stage="page_finished", completed=done
        )
        self.checkpoint("page_finished")

    def _ingest(self, run_id, lease, repo_id):
        def progress(stage, facts):
            if stage in ("eligible", "published"):
                with self.runtime.connect(write=True) as db:
                    row = db.execute(
                        "SELECT facts_json FROM archive_backfill_repositories WHERE run_id=? AND repo_id=?",
                        (run_id, repo_id),
                    ).fetchone()
                    saved = {**json.loads(row[0]), **facts}
                    if stage == "published":
                        saved["published"] = True
                    db.execute(
                        "UPDATE archive_backfill_repositories SET facts_json=? WHERE run_id=? AND repo_id=?",
                        (json.dumps(saved, sort_keys=True), run_id, repo_id),
                    )
            self.checkpoint(stage)

        try:
            result = ingest_one(
                self.runtime,
                repo_id,
                now=datetime.fromtimestamp(self.clock(), timezone.utc),
                lease=lease,
                progress=progress,
            )
            status = result["result"]
            if status == "unchanged" and self._was_published(run_id, repo_id):
                status = "published"
            self._outcome(run_id, repo_id, status, None)
            self.checkpoint("outcome_saved")
        except IneligibleRepository as error:
            reason = "licence" if error.reason.startswith("license") else error.reason
            if reason == "not_public":
                reason = "private"
            self._outcome(
                run_id,
                repo_id,
                "skipped",
                reason,
            )
            self.checkpoint("outcome_saved")
        except RepositoryNotPublic:
            self._outcome(run_id, repo_id, "skipped", "private")
            self.checkpoint("outcome_saved")
        except ArchiveAuthenticationError:
            raise
        except (ArchiveRateLimited, ArchiveUnavailable):
            raise
        except LeaseLost:
            raise
        except RepositoryNotFound:
            # A 404 is ambiguous (private, transferred, deleted) but terminal
            # for this run; retrying it forever would stall the whole backfill.
            self._outcome(run_id, repo_id, "skipped", "not_found")
            self.checkpoint("outcome_saved")
        except RepositoryIdentityMismatch:
            self._outcome(run_id, repo_id, "skipped", "identity_mismatch")
            self.checkpoint("outcome_saved")
        except ArchiveForbidden:
            self._outcome(run_id, repo_id, "skipped", "forbidden")
            self.checkpoint("outcome_saved")
        except ArchiveRequestError as error:
            # 451 is a DMCA/legal block; other unexpected statuses are
            # repository-specific protocol failures, not infrastructure outages.
            status = getattr(error.response, "status", None)
            if status == 451:
                self._outcome(run_id, repo_id, "skipped", "forbidden")
            else:
                self._outcome(run_id, repo_id, "failed", "failed")
            self.checkpoint("outcome_saved")
        except (ArchiveProtocolError, BlobNotFound, BlobIdentityMismatch):
            self._outcome(run_id, repo_id, "failed", "failed")
            self.checkpoint("outcome_saved")
        except IngestError:
            # Data-specific and deterministic: this repository cannot succeed.
            self._outcome(run_id, repo_id, "failed", "failed")
            self.checkpoint("outcome_saved")
        except Exception:
            # Model, Milvus, disk and other infrastructure failures are
            # resumable. Leave the repository pending and stop this run.
            self._stop = "dependency"

    def _repo_status(self, run_id, repo_id):
        with self.runtime.connect() as db:
            row = db.execute(
                "SELECT status FROM archive_backfill_repositories WHERE run_id=? AND repo_id=?",
                (run_id, repo_id),
            ).fetchone()
        return row[0] if row else None

    def _claim_repo(self, run_id, repo_id):
        with self.runtime.connect(write=True) as db:
            db.execute(
                "INSERT INTO archive_backfill_repositories(run_id,repo_id,status) VALUES(?,?, 'pending') ON CONFLICT DO NOTHING",
                (run_id, repo_id),
            )
            return (
                db.execute(
                    "SELECT status FROM archive_backfill_repositories WHERE run_id=? AND repo_id=?",
                    (run_id, repo_id),
                ).fetchone()[0]
                == "pending"
            )

    def _outcome(self, run_id, repo_id, status, reason):
        with self.runtime.connect(write=True) as db:
            db.execute(
                "UPDATE archive_backfill_repositories SET status=?,reason=? WHERE run_id=? AND repo_id=?",
                (status, reason, run_id, repo_id),
            )

    def _was_published(self, run_id, repo_id):
        with self.runtime.connect() as db:
            row = db.execute(
                "SELECT facts_json FROM archive_backfill_repositories WHERE run_id=? AND repo_id=?",
                (run_id, repo_id),
            ).fetchone()
        return bool(row and json.loads(row[0]).get("published"))

    def _admitted(self, run_id):
        with self.runtime.connect() as db:
            return db.execute(
                "SELECT count(*) FROM archive_backfill_repositories WHERE run_id=?",
                (run_id,),
            ).fetchone()[0]

    def _kept_or_pending(self, run_id):
        """Kept plus in-flight rows, so a resume can never exceed ``cap``."""
        with self.runtime.connect() as db:
            return db.execute(
                "SELECT count(*) FROM archive_backfill_repositories WHERE run_id=? "
                "AND status IN ('published','unchanged','pending')",
                (run_id,),
            ).fetchone()[0]

    def _partition_count(self, run_id):
        with self.runtime.connect() as db:
            return db.execute(
                "SELECT count(*) FROM archive_partitions WHERE run_id=?", (run_id,)
            ).fetchone()[0]

    def _pending(self, run_id):
        with self.runtime.connect() as db:
            return (
                db.execute(
                    "SELECT 1 FROM archive_partitions WHERE run_id=? AND state='pending'",
                    (run_id,),
                ).fetchone()
                is not None
            )

    def _unresolved_repos(self, run_id):
        with self.runtime.connect() as db:
            return (
                db.execute(
                    "SELECT 1 FROM archive_backfill_repositories WHERE run_id=? "
                    "AND status IN ('pending','failed') LIMIT 1",
                    (run_id,),
                ).fetchone()
                is not None
            )

    def _finish_completed_parents(self, run_id, lease):
        return finish_completed_parents(self.runtime, self.store, run_id, lease)

    def _defer(self, lease, key, retry):
        self._retry_at = retry
        self._save_state(lease.run_id, {"retry_at": retry})
        self.store.defer(lease, key, retry_at=retry)
        self.store.release(lease)

    def _state(self, run_id):
        with self.runtime.connect(write=True) as db:
            db.execute(
                "INSERT INTO archive_backfill_state(run_id,state_json) VALUES(?, '{}') ON CONFLICT DO NOTHING",
                (run_id,),
            )
            return json.loads(
                db.execute(
                    "SELECT state_json FROM archive_backfill_state WHERE run_id=?",
                    (run_id,),
                ).fetchone()[0]
            )

    def _save_state(self, run_id, state):
        current = self._state(run_id)
        current.update(state)
        with self.runtime.connect(write=True) as db:
            db.execute(
                "UPDATE archive_backfill_state SET state_json=? WHERE run_id=?",
                (json.dumps(current, sort_keys=True), run_id),
            )

    def _replace_page(self, run_id, key, page, record):
        with self.runtime.connect(write=True) as db:
            db.execute(
                "UPDATE archive_backfill_pages SET record_json=? WHERE run_id=? AND partition_key=? AND page=?",
                (json.dumps(record, sort_keys=True), run_id, key, page),
            )

    def _summary(self, run_id, stop_reason, retry_at=None):
        self._write_log(run_id)
        with self.runtime.connect() as db:
            rows = db.execute(
                "SELECT status,reason,facts_json FROM archive_backfill_repositories WHERE run_id=?",
                (run_id,),
            ).fetchall()
            unresolved = db.execute(
                "SELECT count(*) FROM archive_tasks WHERE run_id=? AND stage='unresolved'",
                (run_id,),
            ).fetchone()[0]
            deferred = db.execute(
                "SELECT count(*) FROM archive_tasks WHERE run_id=? AND retry_at IS NOT NULL",
                (run_id,),
            ).fetchone()[0]
        counts = {
            "published": 0,
            "unchanged": 0,
            "failed": 0,
            "pending": 0,
            "eligible": 0,
        }
        skipped, language, stars = {}, {}, {}
        activity = {"30d": 0, "31d-180d": 0, "181d-365d": 0}
        for row in rows:
            if row["status"] in counts:
                counts[row["status"]] += 1
            if row["status"] in ("published", "unchanged"):
                counts["eligible"] += 1
                facts = json.loads(row["facts_json"])
                name = facts.get("language") or "Unknown"
                language[name] = language.get(name, 0) + 1
                age = self.clock() - facts.get("pushed_at", self.clock())
                band = (
                    "30d"
                    if age <= 30 * 86400
                    else "31d-180d"
                    if age <= 180 * 86400
                    else "181d-365d"
                )
                activity[band] += 1
                value = facts.get("stars", 0)
                star_band = (
                    "0"
                    if value == 0
                    else "1-10"
                    if value <= 10
                    else "11-100"
                    if value <= 100
                    else "101+"
                )
                stars[star_band] = stars.get(star_band, 0) + 1
            if row["status"] == "skipped":
                skipped[row["reason"]] = skipped.get(row["reason"], 0) + 1
        unresolved_repos = self._unresolved_repos(run_id)
        curated = (
            stop_reason in ("finished", "cap", "examine")
            and not unresolved
            and not unresolved_repos
        )
        return {
            "run_id": run_id,
            "discovered": self._admitted(run_id),
            "cap": self._cap,
            "examine": self._examine,
            **counts,
            "skipped": skipped,
            "bytes": self.bytes,
            "requests": self.requests,
            "retry_at": retry_at,
            "stop_reason": stop_reason,
            "unresolved_partitions": unresolved,
            "deferred_partitions": deferred,
            "coverage": "curated" if curated else "partial",
            "distribution": {
                "language": language,
                "activity": activity,
                "stars": stars,
            },
        }

    def _write_log(self, run_id):
        with self.runtime.connect() as db:
            rows = db.execute(
                "SELECT record_json FROM archive_backfill_pages WHERE run_id=? ORDER BY partition_key,page",
                (run_id,),
            ).fetchall()
        path = (
            Path(self.runtime.settings.archive_database_path).parent
            / f"backfill-{run_id}.jsonl"
        )
        path.write_text(
            "".join(
                json.dumps(json.loads(row[0]), sort_keys=True) + "\n" for row in rows
            ),
            encoding="utf-8",
        )


def finish_completed_parents(runtime, store, run_id, lease):
    """Only promote a split parent after every durable child is complete."""
    with runtime.connect() as db:
        rows = db.execute(
            "SELECT t.partition_key,t.page FROM archive_tasks t "
            "WHERE t.run_id=? AND t.stage='split'",
            (run_id,),
        ).fetchall()
        ready = [
            row
            for row in rows
            if not db.execute(
                "SELECT 1 FROM archive_partitions WHERE run_id=? "
                "AND json_extract(record,'$.parent_key')=? AND state<>'completed'",
                (run_id, row["partition_key"]),
            ).fetchone()
        ]
    for row in ready:
        store.checkpoint(
            lease,
            row["partition_key"],
            page=row["page"],
            stage="completed",
            completed=True,
        )
    return bool(ready)
