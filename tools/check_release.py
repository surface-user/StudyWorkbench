"""Inspect the staged Windows dependency closure and artifact inventory."""
import argparse
import hashlib
import json
import os
from pathlib import Path

import pefile
from release_inventory import check_backend_install_metadata, stage_files, verify_native_license_texts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", type=Path)
    args = parser.parse_args()
    stage = args.stage.resolve()
    payload = stage_files(stage)
    check_backend_install_metadata(stage / 'backend')
    inventory = json.loads((stage / "build-inventory.json").read_text(encoding="utf-8"))
    if inventory["python"] != "3.13.17":
        raise ValueError("Unexpected Python version in the release inventory")
    expected = set(inventory["files"])
    if set(payload) != expected:
        raise ValueError(f"Release inventory mismatch: {len(expected - payload.keys())} missing, "
                         f"{len(payload.keys() - expected)} unlisted")
    if any(path.suffix.lower() == '.db' for path in payload.values()):
        raise ValueError("Personal database must not be shipped")
    for relative, expected in inventory["files"].items():
        path = payload[relative]
        with path.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != expected:
                raise ValueError(f"SHA-256 mismatch: {relative}")
    verify_native_license_texts(stage, payload, inventory.get("native_license_texts"))
    files = {path.name.lower() for path in payload.values()}
    if "python313.dll" not in files or "python312.dll" in files:
        raise ValueError("Unexpected Python DLLs in the release")
    missing = set()
    for path in payload.values():
        if path.suffix.lower() not in {".exe", ".dll", ".pyd"}:
            continue
        pe = pefile.PE(str(path), fast_load=True)
        try:
            relative = path.relative_to(stage)
            if (len(relative.parts) == 1
                    or relative.as_posix().lower() == 'backend/study_backend.exe'
                    or (relative.parts[0].lower() == 'backend' and path.suffix.lower() in {'.dll', '.pyd'})):
                if (pe.FILE_HEADER.Machine != pefile.MACHINE_TYPE['IMAGE_FILE_MACHINE_AMD64']
                        or pe.OPTIONAL_HEADER.Magic != pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS):
                    raise ValueError(f'Expected x64 PE32+ image: {relative.as_posix()}')
            pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
            for entry in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
                name = entry.dll.decode("ascii").lower()
                if name.startswith(("api-ms-", "ext-ms-")):
                    continue
                system = Path(os.environ["SystemRoot"]) / "System32" / name
                if name not in files and not system.is_file():
                    missing.add((path.relative_to(stage).as_posix(), name))
                if name.startswith(("msvcp", "vcruntime")) and name not in files:
                    raise ValueError(f"CRT must be app-local: {name}")
        finally:
            pe.close()
    if missing:
        raise ValueError(f"Missing PE imports: {sorted(missing)}")
    print(f"PASS: {len(inventory['files'])} file hashes, CPython version, no database, main-process x64 headers, PE imports available; not a clean-VM test")


if __name__ == "__main__":
    main()
