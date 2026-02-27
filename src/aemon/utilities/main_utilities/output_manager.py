"""Output directory management helpers for AEMON pipeline runs.

This module centralizes the logic for organizing pipeline output folders. Each
account gets its own base directory (for example, ``outputs/aemon``). Inside
that directory we maintain a ``latest`` folder that always exposes the most
recent run, while previous runs are archived under ``archive/<timestamp>``.

The manager handles rotating the ``latest`` directory before a new run starts
and provides simple helpers for writing run metadata.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional


RUN_INFO_FILENAME = "run_info.json"


@dataclass
class OutputRunContext:
    """Metadata about an output directory for a single pipeline run."""

    timestamp: str
    base_dir: Path
    latest_dir: Path
    archive_dir: Path
    info_file: Path


class OutputDirectoryManager:
    """Manage per-account output directories and history rotation."""

    def __init__(self, base_output_dir: Path, account_id: Optional[str] = None) -> None:
        """Initialize the manager.

        Args:
            base_output_dir: Root directory for all outputs for the account.
            account_id: Optional account identifier used for metadata context.
        """

        self.account_id = account_id or "legacy"
        self.base_output_dir = Path(base_output_dir)
        self.latest_dir = self.base_output_dir / "latest"
        self.archive_dir = self.base_output_dir / "archive"
        self.base_output_dir.mkdir(parents=True, exist_ok=True)
        self.archive_dir.mkdir(parents=True, exist_ok=True)

    def prepare_run(self) -> OutputRunContext:
        """Prepare directories for a new pipeline run.

        Returns:
            OutputRunContext describing the prepared folders.
        """

        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        self._migrate_legacy_outputs()
        self._rotate_latest_if_needed()

        if self.latest_dir.exists():
            self._cleanup_directory(self.latest_dir)

        self.latest_dir.mkdir(parents=True, exist_ok=True)
        context = OutputRunContext(
            timestamp=timestamp,
            base_dir=self.base_output_dir,
            latest_dir=self.latest_dir,
            archive_dir=self.archive_dir,
            info_file=self.latest_dir / RUN_INFO_FILENAME,
        )
        self._write_run_info(context, status="in_progress")
        return context

    def finalize_run(
        self,
        context: OutputRunContext,
        *,
        status: str = "success",
        extra_metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Update the run info file after a run finishes."""

        metadata = {
            "account_id": self.account_id,
            "timestamp": context.timestamp,
            "status": status,
            "updated_at": datetime.utcnow().isoformat(),
        }
        if extra_metadata:
            metadata.update(extra_metadata)

        context.info_file.write_text(json.dumps(metadata, indent=2))

    def archive_current_run(self) -> Optional[Path]:
        """Archive the current latest directory after a run completes.
        
        Copies the latest directory contents to archive while keeping the latest
        directory in place so it always exists with the most recent run's files.
        
        Returns:
            Path to the archived directory if successful, None if no latest directory exists.
        """
        if not self.latest_dir.exists():
            return None

        previous_info = self._read_run_info(self.latest_dir)
        previous_timestamp = previous_info.get("timestamp") if previous_info else None
        if not previous_timestamp:
            previous_timestamp = self._derive_timestamp_from_dir(self.latest_dir)

        destination = self._resolve_archive_destination(previous_timestamp)
        destination.parent.mkdir(parents=True, exist_ok=True)
        self._cleanup_directory(destination)
        
        # Copy latest directory contents to archive (instead of renaming)
        # This keeps the latest directory in place for user access
        shutil.copytree(self.latest_dir, destination, dirs_exist_ok=False)
        
        return destination

    def get_latest_directory(self) -> Path:
        """Return the path to the latest output directory."""

        return self.latest_dir

    def _rotate_latest_if_needed(self) -> None:
        """Archive existing ``latest`` directory before a new run starts.
        
        Copies the latest directory to archive, then cleans latest to prepare
        for the new run. This ensures latest always exists.
        """

        if not self.latest_dir.exists():
            return

        previous_info = self._read_run_info(self.latest_dir)
        previous_timestamp = previous_info.get("timestamp") if previous_info else None
        if not previous_timestamp:
            previous_timestamp = self._derive_timestamp_from_dir(self.latest_dir)

        destination = self._resolve_archive_destination(previous_timestamp)
        destination.parent.mkdir(parents=True, exist_ok=True)
        self._cleanup_directory(destination)
        
        # Copy latest directory contents to archive (instead of renaming)
        # Then clean latest for the new run
        shutil.copytree(self.latest_dir, destination, dirs_exist_ok=False)
        self._cleanup_directory(self.latest_dir)

    def _read_run_info(self, directory: Path) -> Dict[str, Any]:
        """Read run metadata from a directory if available."""

        info_file = directory / RUN_INFO_FILENAME
        if not info_file.exists():
            return {}
        try:
            return json.loads(info_file.read_text())
        except json.JSONDecodeError:
            return {}

    def _derive_timestamp_from_dir(self, directory: Path) -> str:
        """Create a timestamp string based on directory metadata."""

        try:
            mtime = directory.stat().st_mtime
            return datetime.fromtimestamp(mtime).strftime("%Y%m%d_%H%M%S")
        except OSError:
            return datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    def _resolve_archive_destination(self, timestamp: str) -> Path:
        """Resolve an archive destination, avoiding collisions."""

        candidate = self.archive_dir / timestamp
        if not candidate.exists():
            return candidate

        suffix = 1
        while True:
            candidate = self.archive_dir / f"{timestamp}_{suffix:02d}"
            if not candidate.exists():
                return candidate
            suffix += 1

    def _migrate_legacy_outputs(self) -> None:
        """Move legacy root-level output folders into the archive."""

        root_dir = Path.cwd()
        prefixes = []
        if self.account_id and self.account_id != "legacy":
            prefixes.append(f"{self.account_id}_outputs_")
        prefixes.append("aemon_outputs_")

        for prefix in prefixes:
            for legacy_dir in sorted(root_dir.glob(f"{prefix}*")):
                if not legacy_dir.is_dir():
                    continue

                try:
                    legacy_dir.relative_to(self.base_output_dir)
                    continue
                except ValueError:
                    pass

                timestamp = legacy_dir.name.replace(prefix, "", 1)
                if not timestamp:
                    timestamp = self._derive_timestamp_from_dir(legacy_dir)

                destination = self._resolve_archive_destination(timestamp)
                destination.parent.mkdir(parents=True, exist_ok=True)
                try:
                    legacy_dir.rename(destination)
                except OSError:
                    continue

    def _write_run_info(
        self,
        context: OutputRunContext,
        *,
        status: str,
        extra_metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Write run metadata to the info file in the latest directory."""

        metadata: Dict[str, Any] = {
            "account_id": self.account_id,
            "timestamp": context.timestamp,
            "status": status,
            "created_at": datetime.utcnow().isoformat(),
        }
        if extra_metadata:
            metadata.update(extra_metadata)
        context.info_file.write_text(json.dumps(metadata, indent=2))

    @staticmethod
    def _cleanup_directory(directory: Path) -> None:
        """Ensure the target directory does not exist before reuse."""

        if not directory.exists():
            return

        if directory.is_dir():
            for child in directory.iterdir():
                if child.is_dir():
                    OutputDirectoryManager._cleanup_directory(child)
                else:
                    child.unlink()
            directory.rmdir()
        else:
            directory.unlink()


