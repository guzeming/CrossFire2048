"""Verify a publishable component against its manifest; no Unity/voice/gameplay run."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

repo = Path(__file__).resolve().parents[2]
manifest = json.loads((repo / "Assets/Resources/Config/AssistantPackage.json").read_text(encoding="utf-8-sig"))
directory = Path(sys.argv[1]) if len(sys.argv) > 1 else repo / "Builds/OptionalContent/ai-voice" / manifest["version"]
published = json.loads((directory / "manifest.json").read_text(encoding="utf-8-sig"))
assert published == manifest, "Embedded and published manifests differ"
archive = directory / manifest["archiveFile"]
assert archive.stat().st_size == manifest["downloadBytes"]
with archive.open("rb") as stream:
    assert hashlib.file_digest(stream, "sha256").hexdigest() == manifest["sha256"]
files = {item["path"]: item for item in manifest["files"]}
with zipfile.ZipFile(archive) as package:
    assert set(package.namelist()) == set(files), "Archive entries differ from manifest"
    assert len(package.infolist()) == len(files), "Duplicate entries"
    for entry in package.infolist():
        item = files[entry.filename]
        assert entry.file_size == item["bytes"]
        with package.open(entry) as stream:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == item["sha256"], entry.filename
    assert all(not name.startswith("downloads/") and not name.endswith(".pdb") for name in files)
    for required in ("dialogue.gguf", "host/Blacktide.LocalAssistant.exe", "llama/llama-server.exe",
                     "sherpa-onnx-streaming-zipformer-small-ctc-zh-int8-2025-04-01/model.int8.onnx"):
        assert required in files, required
assert sum(item["bytes"] for item in files.values()) == manifest["installedBytes"]
output = repo / ".build-check/component-package"
output.mkdir(parents=True, exist_ok=True)
report = dict(passed=True, version=manifest["version"], archive=str(archive), files=len(files),
              download_bytes=manifest["downloadBytes"], installed_bytes=manifest["installedBytes"],
              sha256=manifest["sha256"], checks="archive hash/size, all entry hashes/sizes, runtime/model completeness, no cache/debug artifacts")
(output / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("COMPONENT_PACKAGE_VERIFY_PASS: " + json.dumps(report, ensure_ascii=False))
