"""Typed Modly 0.5.2 HTTP adapter with offline fixture replay (M01-A / #5)."""

from __future__ import annotations

import json
import mimetypes
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Protocol

from hollow_forge.adapters import AdapterDescriptor
from hollow_forge.fixtures import load_fixture
from hollow_forge.provenance import sha256_file
from hollow_forge.workspace import WorkspaceBoundary

DESCRIPTOR = AdapterDescriptor(
    name="modly",
    kind="3d-reconstruction",
    implemented=True,
    tracking_issue=5,
    description="Local Modly 0.5.2 HTTP worker (TRELLIS.2, Hunyuan3D, PartCrafter) with fixture replay.",
)


class ModlyError(RuntimeError):
    """Base error for Modly adapter operations."""


class ModlyCapabilityError(ModlyError):
    """Raised when a requested Modly model or optimization op is missing or not downloaded."""


class ModlyTimeoutError(ModlyError):
    """Raised when a Modly job exceeds its poll timeout."""


class ModlyCancelledError(ModlyError):
    """Raised when a Modly job terminates in the cancelled state."""


@dataclass(frozen=True, slots=True)
class ModlyModelCapability:
    id: str
    name: str
    version: str
    vram_gb: float
    hf_repo: str
    downloaded: bool
    loaded: bool
    active: bool
    tags: tuple[str, ...]

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> ModlyModelCapability:
        return cls(
            id=str(raw["id"]),
            name=str(raw.get("name", "")),
            version=str(raw.get("version", "")),
            vram_gb=float(raw.get("vram_gb") or 0),
            hf_repo=str(raw.get("hf_repo", "")),
            downloaded=bool(raw.get("downloaded", False)),
            loaded=bool(raw.get("loaded", False)),
            active=bool(raw.get("active", False)),
            tags=tuple(str(t) for t in raw.get("tags", [])),
        )


@dataclass(frozen=True, slots=True)
class ModlyCapabilityReport:
    api_version: str
    route_count: int
    service: str
    models: tuple[ModlyModelCapability, ...]
    optimize_ops: tuple[str, ...]
    extension_errors: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "api_version": self.api_version,
            "route_count": self.route_count,
            "service": self.service,
            "models": [asdict(m) for m in self.models],
            "optimize_ops": list(self.optimize_ops),
            "extension_errors": dict(self.extension_errors),
        }


@dataclass(frozen=True, slots=True)
class ModlyJobStatus:
    job_id: str
    status: str
    progress: float
    message: str
    output_url: str | None = None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class ModlyRunArtifact:
    job_id: str
    model_id: str
    output_url: str
    local_path: Path
    sha256: str
    size_bytes: int


class ModlyTransport(Protocol):
    """Minimal transport interface enabling both live HTTP and offline fixture replay."""

    def get_json(self, path: str) -> Any: ...
    def post_json(self, path: str, payload: dict[str, Any]) -> Any: ...
    def post_multipart(self, path: str, fields: dict[str, str], file_field: str, file_path: Path) -> Any: ...
    def download_bytes(self, path: str) -> bytes: ...


class HttpModlyTransport:
    """Stdlib urllib transport for a local Modly FastAPI server."""

    def __init__(self, base_url: str = "http://127.0.0.1:8765", timeout_seconds: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def get_json(self, path: str) -> Any:
        url = f"{self.base_url}{path}"
        try:
            with urllib.request.urlopen(url, timeout=self.timeout_seconds) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise ModlyError(f"GET {url} failed: {exc}") from exc

    def post_json(self, path: str, payload: dict[str, Any]) -> Any:
        url = f"{self.base_url}{path}"
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw.strip() else {}
        except urllib.error.URLError as exc:
            raise ModlyError(f"POST {url} failed: {exc}") from exc

    def post_multipart(self, path: str, fields: dict[str, str], file_field: str, file_path: Path) -> Any:
        url = f"{self.base_url}{path}"
        boundary = f"----HollowForge{uuid.uuid4().hex}"
        chunks: list[bytes] = []
        for k, v in fields.items():
            chunks.append(
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{k}"\r\n\r\n'
                f"{v}\r\n".encode()
            )
        file_bytes = file_path.read_bytes()
        mime = mimetypes.guess_type(file_path.name)[0] or "image/png"
        chunks.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'
            f"Content-Type: {mime}\r\n\r\n".encode()
        )
        chunks.append(file_bytes)
        chunks.append(f"\r\n--{boundary}--\r\n".encode())
        body = b"".join(chunks)
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise ModlyError(f"POST {url} failed ({exc.code}): {detail}") from exc
        except urllib.error.URLError as exc:
            raise ModlyError(f"POST {url} failed: {exc}") from exc

    def download_bytes(self, path: str) -> bytes:
        quoted = urllib.parse.quote(path, safe="/")
        url = f"{self.base_url}{quoted}"
        try:
            with urllib.request.urlopen(url, timeout=self.timeout_seconds) as resp:
                return resp.read()
        except urllib.error.URLError as exc:
            raise ModlyError(f"GET {url} failed: {exc}") from exc


class FixtureModlyTransport:
    """Offline replay transport backed by modly_capabilities_snapshot.json and scripted job states."""

    def __init__(
        self,
        snapshot: dict[str, Any] | None = None,
        *,
        job_statuses: list[dict[str, Any]] | None = None,
        artifact_bytes: bytes = b"glTF\x02\x00\x00\x00hollow-forge-smoke-glb",
    ) -> None:
        self.snapshot = snapshot or load_fixture("modly_capabilities_snapshot.json")
        self._statuses = list(
            job_statuses
            or [
                {"status": "running", "progress": 0.4, "message": "Running Trellis.2 pipeline..."},
                {
                    "status": "done",
                    "progress": 1.0,
                    "message": "Done",
                    "output_url": "/workspace/HollowForge/smoke_mesh.glb",
                },
            ]
        )
        self._artifact_bytes = artifact_bytes
        self.cancelled_jobs: list[str] = []
        self.submitted_jobs: list[dict[str, Any]] = []
        self._poll_index = 0

    def get_json(self, path: str) -> Any:
        if path == "/health":
            return self.snapshot["health"]
        if path == "/openapi.json":
            oa = self.snapshot["openapi"]
            return {"info": {"title": oa["title"], "version": oa["version"]}, "paths": {str(i): {} for i in range(oa["route_count"])}}
        if path == "/model/all":
            return self.snapshot["models"]
        if path == "/optimize/ops":
            return [{"id": op} for op in self.snapshot["optimize_ops"]]
        if path == "/extensions/errors":
            return self.snapshot.get("extension_errors", {})
        if path.startswith("/generate/status/"):
            job_id = path.removeprefix("/generate/status/")
            if job_id in self.cancelled_jobs:
                return {"job_id": job_id, "status": "cancelled", "progress": 0.0, "message": "Cancelled"}
            idx = min(self._poll_index, len(self._statuses) - 1)
            self._poll_index += 1
            return {"job_id": job_id, **self._statuses[idx]}
        raise ModlyError(f"Fixture transport does not implement GET {path}")

    def post_json(self, path: str, payload: dict[str, Any]) -> Any:
        if path.startswith("/generate/cancel/"):
            job_id = path.removeprefix("/generate/cancel/")
            self.cancelled_jobs.append(job_id)
            return {"job_id": job_id, "cancelled": True}
        if path == "/model/unload-all":
            return {"unloaded": True}
        raise ModlyError(f"Fixture transport does not implement POST {path}")

    def post_multipart(self, path: str, fields: dict[str, str], file_field: str, file_path: Path) -> Any:
        if path == "/generate/from-image":
            job_id = f"fixture_job_{len(self.submitted_jobs) + 1:03d}"
            self.submitted_jobs.append({"job_id": job_id, "fields": dict(fields), "file": file_path.name})
            return {"job_id": job_id}
        raise ModlyError(f"Fixture transport does not implement multipart POST {path}")

    def download_bytes(self, path: str) -> bytes:
        return self._artifact_bytes


class ModlyAdapter:
    """Typed HollowForge adapter for Modly 0.5.2 local 3D workflows."""

    descriptor = DESCRIPTOR

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8765",
        *,
        transport: ModlyTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.transport: ModlyTransport = transport or HttpModlyTransport(base_url=self.base_url)

    def is_available(self) -> bool:
        try:
            health = self.transport.get_json("/health")
            return isinstance(health, dict) and health.get("status") == "ok"
        except ModlyError:
            return False

    def discover(self) -> ModlyCapabilityReport:
        health = self.transport.get_json("/health")
        openapi = self.transport.get_json("/openapi.json")
        raw_models = self.transport.get_json("/model/all")
        raw_ops = self.transport.get_json("/optimize/ops")
        ext_errors = self.transport.get_json("/extensions/errors")

        models = tuple(ModlyModelCapability.from_dict(m) for m in raw_models)
        ops = tuple(str(op["id"]) for op in raw_ops if isinstance(op, dict) and "id" in op)
        return ModlyCapabilityReport(
            api_version=str(openapi.get("info", {}).get("version", "unknown")),
            route_count=len(openapi.get("paths", {})),
            service=str(health.get("service", "modly")),
            models=models,
            optimize_ops=ops,
            extension_errors=ext_errors if isinstance(ext_errors, dict) else {},
        )

    def require_model(self, model_id: str, *, require_downloaded: bool = True) -> ModlyModelCapability:
        report = self.discover()
        match = next((m for m in report.models if m.id == model_id), None)
        if match is None:
            available = ", ".join(m.id for m in report.models)
            raise ModlyCapabilityError(
                f"Modly model '{model_id}' is not installed. Available models: {available}"
            )
        if require_downloaded and not match.downloaded:
            raise ModlyCapabilityError(
                f"Modly model '{model_id}' ({match.hf_repo}) is registered but weights are not downloaded locally."
            )
        return match

    def submit_image(
        self,
        image_path: Path,
        *,
        model_id: str = "trellis2/generate",
        params: dict[str, Any] | None = None,
        collection: str = "HollowForge",
        remesh: str = "none",
    ) -> str:
        if not image_path.is_file():
            raise FileNotFoundError(f"Input image not found: {image_path}")
        self.require_model(model_id, require_downloaded=True)
        res = self.transport.post_multipart(
            "/generate/from-image",
            fields={
                "model_id": model_id,
                "collection": collection,
                "remesh": remesh,
                "params": json.dumps(params or {}),
            },
            file_field="image",
            file_path=image_path,
        )
        job_id = res.get("job_id")
        if not isinstance(job_id, str) or not job_id:
            raise ModlyError(f"Modly /generate/from-image returned no job_id: {res}")
        return job_id

    def poll(
        self,
        job_id: str,
        *,
        timeout_seconds: float = 300.0,
        poll_interval: float = 0.5,
        cancel_on_timeout: bool = True,
    ) -> ModlyJobStatus:
        deadline = time.monotonic() + timeout_seconds
        while True:
            raw = self.transport.get_json(f"/generate/status/{job_id}")
            st = ModlyJobStatus(
                job_id=job_id,
                status=str(raw.get("status", "unknown")),
                progress=float(raw.get("progress") or 0.0),
                message=str(raw.get("message", "")),
                output_url=raw.get("output_url"),
                error=raw.get("error"),
            )
            if st.status in ("done", "completed"):
                return st
            if st.status == "cancelled":
                raise ModlyCancelledError(f"Modly job '{job_id}' was cancelled: {st.message}")
            if st.status in ("failed", "error"):
                raise ModlyError(f"Modly job '{job_id}' failed: {st.error or st.message}")
            if time.monotonic() >= deadline:
                if cancel_on_timeout:
                    self.cancel(job_id)
                raise ModlyTimeoutError(
                    f"Modly job '{job_id}' timed out after {timeout_seconds:.1f}s (last status={st.status})"
                )
            time.sleep(poll_interval)

    def cancel(self, job_id: str) -> dict[str, Any]:
        return self.transport.post_json(f"/generate/cancel/{job_id}", {})

    def collect_output(
        self,
        job_status: ModlyJobStatus,
        *,
        model_id: str,
        boundary: WorkspaceBoundary,
        dest_relpath: str,
    ) -> ModlyRunArtifact:
        if not job_status.output_url:
            raise ModlyError(f"Job '{job_status.job_id}' completed without an output_url")
        dest = boundary.resolve_within(dest_relpath)
        dest.parent.mkdir(parents=True, exist_ok=True)
        payload = self.transport.download_bytes(job_status.output_url)
        dest.write_bytes(payload)
        return ModlyRunArtifact(
            job_id=job_status.job_id,
            model_id=model_id,
            output_url=job_status.output_url,
            local_path=dest,
            sha256=sha256_file(dest),
            size_bytes=len(payload),
        )

    def run_image_job(
        self,
        image_path: Path,
        *,
        boundary: WorkspaceBoundary,
        dest_relpath: str,
        model_id: str = "trellis2/generate",
        params: dict[str, Any] | None = None,
        timeout_seconds: float = 300.0,
        poll_interval: float = 0.5,
    ) -> ModlyRunArtifact:
        job_id = self.submit_image(image_path, model_id=model_id, params=params)
        status = self.poll(job_id, timeout_seconds=timeout_seconds, poll_interval=poll_interval)
        return self.collect_output(status, model_id=model_id, boundary=boundary, dest_relpath=dest_relpath)

    def unload_all(self) -> dict[str, Any]:
        return self.transport.post_json("/model/unload-all", {})
