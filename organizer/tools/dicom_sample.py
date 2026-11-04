"""Bounded public synthetic DICOM sampling and allowlisted metadata extraction."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

SOURCE = "https://synthea-open-data.s3.amazonaws.com/"
PREFIX = "coherent/unzipped/dicom/"
DATASET = "synthea-coherent"
LICENSE = "CC-BY-4.0"
ATTRIBUTION = (
    "MITRE Synthea Coherent Data Set; Walonoski et al., Electronics 2022, 11(8),1199; "
    "https://doi.org/10.3390/electronics11081199"
)


def checksum(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def catalog():
    namespace = {"s": "http://s3.amazonaws.com/doc/2006-03-01/"}
    rows, token, seen = [], None, set()
    for _ in range(100):
        query = {"list-type": "2", "prefix": PREFIX, "max-keys": "1000"}
        if token:
            query["continuation-token"] = token
        with urllib.request.urlopen(SOURCE + "?" + urllib.parse.urlencode(query), timeout=60) as response:
            root = ET.fromstring(response.read(4 * 1024 * 1024))
        for node in root.findall("s:Contents", namespace):
            key = node.find("s:Key", namespace).text
            size = int(node.find("s:Size", namespace).text)
            if key.startswith(PREFIX) and key.endswith(".dcm") and size > 0:
                rows.append({"key": key, "bytes": size,
                             "etag": node.find("s:ETag", namespace).text.strip('"')})
        if root.find("s:IsTruncated", namespace).text != "true":
            return sorted(rows, key=lambda row: row["key"])
        token = root.find("s:NextContinuationToken", namespace).text
        if token in seen:
            raise ValueError("Repeated source continuation token")
        seen.add(token)
    raise ValueError("Source listing exceeded bound")


def sample(directory, count=3, max_bytes=128 * 1024 * 1024):
    """Keep the original selection pinned locally; never emit object names or headers."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    manifest_path = directory / "package.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if len(manifest["objects"]) != count:
            raise ValueError("Sample count changed; use a different local staging directory")
        for entry in manifest["objects"]:
            path = directory / entry["file"]
            if path.stat().st_size != entry["bytes"] or checksum(path) != entry["sha256"]:
                raise ValueError("Pinned sample changed or incomplete")
        if sum(entry["bytes"] for entry in manifest["objects"]) > max_bytes:
            raise ValueError("Pinned sample exceeds byte limit")
        return manifest
    available = catalog()
    selected, total = [], 0
    for entry in available:
        if total + entry["bytes"] <= max_bytes:
            selected.append(entry)
            total += entry["bytes"]
        if len(selected) == count:
            break
    if len(selected) != count:
        raise ValueError("Not enough source objects within configured byte limit")
    objects = []
    for entry in selected:
        target = directory / (fingerprint(entry["key"]) + ".dcm")
        request = urllib.request.Request(
            SOURCE + urllib.parse.quote(entry["key"], safe="/"),
            headers={"If-Match": '"' + entry["etag"] + '"'})
        partial = target.with_suffix(".partial")
        try:
            with urllib.request.urlopen(request, timeout=120) as response, partial.open("wb") as stream:
                size = 0
                while block := response.read(1024 * 1024):
                    size += len(block)
                    if size > entry["bytes"]:
                        raise ValueError("Source object exceeded advertised byte size")
                    stream.write(block)
            if size != entry["bytes"]:
                raise ValueError("Incomplete source download")
            partial.replace(target)
        finally:
            partial.unlink(missing_ok=True)
        objects.append({**entry, "file": target.name, "sha256": checksum(target)})
    manifest = {"version": 1, "dataset": DATASET, "license": LICENSE,
                "attribution": ATTRIBUTION, "objects": objects}
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def metadata(path, entry):
    """Return no names, birth dates, accession numbers, free text, or private tags."""
    import pydicom
    from pydicom.uid import UID

    ds = pydicom.dcmread(path)
    fields = {
        "study_uid": "StudyInstanceUID", "series_uid": "SeriesInstanceUID",
        "instance_uid": "SOPInstanceUID", "sop_class_uid": "SOPClassUID",
    }
    values = {name: str(getattr(ds, tag, "")) for name, tag in fields.items()}
    if not all(value and UID(value).is_valid for value in values.values()):
        raise ValueError("Invalid required DICOM UID")
    if str(ds.file_meta.MediaStorageSOPInstanceUID) != values["instance_uid"]:
        raise ValueError("File meta and dataset instance UIDs disagree")
    if str(ds.file_meta.MediaStorageSOPClassUID) != values["sop_class_uid"]:
        raise ValueError("File meta and dataset SOP classes disagree")
    rows, columns = int(ds.Rows), int(ds.Columns)
    frames = int(getattr(ds, "NumberOfFrames", 1))
    samples = int(getattr(ds, "SamplesPerPixel", 1))
    bits = int(ds.BitsAllocated)
    if min(rows, columns, frames, samples, bits) <= 0 or rows * columns * frames * samples * ((bits + 7) // 8) > 256 * 1024 * 1024:
        raise ValueError("Pixel decode memory bound exceeded")
    pixels = ds.pixel_array
    if pixels.size != rows * columns * frames * samples:
        raise ValueError("Decoded pixels do not match declared dimensions")
    modality = str(getattr(ds, "Modality", ""))
    if not re.fullmatch(r"[A-Z0-9_]{1,16}", modality):
        raise ValueError("Invalid modality")
    return {
        **values, "modality": modality, "rows": rows, "columns": columns, "frames": frames,
        "transfer_syntax_uid": str(ds.file_meta.TransferSyntaxUID),
        "sha256": entry["sha256"], "bytes": entry["bytes"], "file": entry["file"],
        "source_patient_hash": fingerprint([DATASET, str(getattr(ds, "PatientID", ""))]),
        "dataset": DATASET, "license": LICENSE, "decoded": True,
    }


def validate_instances(rows):
    """Reject every member of an inconsistent UID family, not just the later copy."""
    conflicts = set()
    for key, payload in [
        ("instance_uid", ("sha256",)),
        ("series_uid", ("study_uid", "modality", "source_patient_hash")),
        ("study_uid", ("source_patient_hash",)),
    ]:
        grouped = {}
        for row in rows:
            grouped.setdefault(row[key], set()).add(tuple(row[name] for name in payload))
        conflicts.update(row["sha256"] for row in rows if len(grouped[row[key]]) > 1)
    unique, rejected = {}, []
    for row in rows:
        if row["sha256"] in conflicts:
            rejected.append({"sha256": row["sha256"], "reason": "conflicting_uid_family"})
        else:
            unique[row["instance_uid"]] = row
    return list(unique.values()), rejected
