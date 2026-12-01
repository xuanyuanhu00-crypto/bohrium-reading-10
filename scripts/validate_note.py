"""Check a structured note against its local schema, references and source bundle."""

import argparse
from datetime import datetime
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import sys

from jsonschema import Draft202012Validator


SCHEMA = Path(__file__).resolve().parents[1] / "references" / "paper-note.schema.json"
CLAIM_KINDS = {
    "direct_observation": "author_reported",
    "author_interpretation": "author_reported",
    "ai_inference": "researcher_inference",
    "human_insight": "researcher_inference",
    "unverified_hypothesis": "proposed",
}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def index_records(records, key):
    result = {}
    for record in records:
        identity = record[key]
        if identity in result:
            raise ValueError(f"duplicate {key}: {identity}")
        result[identity] = record
    return result


def check_ids(values, index, field):
    missing = set(values) - index.keys()
    if missing:
        raise ValueError(f"{field}: unknown IDs {', '.join(sorted(missing))}")


def check_locator(locator, document, field):
    if locator["kind"] == "pdf_page":
        count = document.get("file", {}).get("page_count")
        if count is not None and locator["page_index"] > count:
            raise ValueError(f"{field}.page_index: beyond source page count")
    if locator["kind"] == "markdown_line" and locator["line_start"] > locator["line_end"]:
        raise ValueError(f"{field}: line range is reversed")
    if "bbox" in locator:
        left, top, right, bottom = locator["bbox"]
        if not (0 <= left <= right <= 1 and 0 <= top <= bottom <= 1):
            raise ValueError(f"{field}.bbox: invalid normalized region")


def check_claims(claims, evidence, run_id):
    human_claim_ids = set()
    for claim_id, claim in claims.items():
        epistemic = claim["epistemic_kind"]
        if claim["created_by_run_id"] != run_id or claim["kind"] != CLAIM_KINDS[epistemic]:
            raise ValueError(f"{claim_id}: inconsistent creation run or epistemic kind")
        links = claim["evidence_links"]
        check_ids((link["evidence_id"] for link in links), evidence, claim_id)
        if epistemic in {"direct_observation", "author_interpretation"} and not any(
            link["relation"] == "support" for link in links
        ):
            raise ValueError(f"{claim_id}: {epistemic} needs a supporting source link")
        if epistemic == "ai_inference" and not links:
            raise ValueError(f"{claim_id}: {epistemic} needs source evidence")
        if epistemic == "human_insight":
            if "human_input" not in claim:
                raise ValueError(f"{claim_id}: human insight requires confirmed human input")
            human_claim_ids.add(claim_id)
        elif "human_input" in claim:
            raise ValueError(f"{claim_id}: human input field requires kind human_insight")
        status = claim["review_status"]
        if epistemic == "unverified_hypothesis" and status == "verified":
            raise ValueError(f"{claim_id}: an unverified hypothesis cannot be verified")
        if status == "verified" and ("review_confirmation" not in claim or
                                     not any(link["relation"] == "support" for link in links)):
            raise ValueError(f"{claim_id}: verified needs review confirmation and support evidence")
    return human_claim_ids


def check_source(bundle, source, documents, evidence):
    if source["bundle_id"] not in bundle["run"]["parent_bundle_ids"]:
        raise ValueError("run.parent_bundle_ids: source bundle is missing")
    upstream = index_records(source["evidence"], "evidence_id")
    for evidence_id in upstream.keys() & evidence.keys():
        if upstream[evidence_id] != evidence[evidence_id]:
            raise ValueError(f"{evidence_id}: upstream evidence changed")
    if upstream and not upstream.keys() & evidence.keys():
        raise ValueError("evidence: no original evidence reused from the supplied source bundle")
    for old in source["documents"]:
        entry = documents.get(old["document_id"])
        if entry is None:
            continue
        for key in ("sha256", "page_count"):
            if key in old.get("file", {}) and entry.get("file", {}).get(key) != old["file"][key]:
                raise ValueError(f"{entry['document_id']}: source {key} changed")
        if "doi" in old["metadata"] and entry["metadata"].get("doi") != old["metadata"]["doi"]:
            raise ValueError(f"{entry['document_id']}: source DOI record changed")
    for issue in source["issues"]:
        if issue not in bundle["issues"]:
            raise ValueError(f"issues: missing upstream issue {issue['code']}")


def validate_note(bundle, source=None, output_directory=None):
    schema = load_json(SCHEMA)
    Draft202012Validator.check_schema(schema)
    error = next(Draft202012Validator(schema).iter_errors(bundle), None)
    if error is not None:
        raise ValueError(f"{error.json_path}: {error.message}")

    run = bundle["run"]
    for field in ("started_at", "finished_at"):
        if field in run and datetime.fromisoformat(run[field].replace("Z", "+00:00")).utcoffset() is None:
            raise ValueError(f"run.{field}: expected a timestamp with a time zone")
    documents = index_records(bundle["documents"], "document_id")
    evidence = index_records(bundle["evidence"], "evidence_id")
    for identity, document in documents.items():
        file_path = document.get("file", {}).get("path")
        if file_path and (PurePosixPath(file_path).is_absolute() or PureWindowsPath(file_path).drive or
                          "\\" in file_path or ".." in PurePosixPath(file_path).parts):
            raise ValueError(f"{identity}.file.path: expected a portable relative path")
        for block in document.get("blocks", []):
            check_ids(block["evidence_ids"], evidence, f"{identity}.blocks")
            if any(evidence[evidence_id]["document_id"] != identity for evidence_id in block["evidence_ids"]):
                raise ValueError(f"{identity}.blocks: evidence belongs to another document")
    for identity, record in evidence.items():
        check_ids([record["document_id"]], documents, identity)
        check_locator(record["locator"], documents[record["document_id"]], identity)

    claims = index_records(bundle["claims"], "claim_id")
    human_claim_ids = check_claims(claims, evidence, run["run_id"])
    covered_claims = set()
    for section in bundle["note"]["sections"]:
        check_ids(section["claim_ids"], claims, f"note.sections[{section['title']}]")
        covered_claims.update(section["claim_ids"])
    if run["status"] == "succeeded" and (not claims or claims.keys() - human_claim_ids - covered_claims):
        raise ValueError("note.sections: successful note needs claims assigned to source-aligned sections")
    index_records(bundle["artifacts"], "artifact_id")
    paths = index_records(bundle["artifacts"], "path")
    expected_paths = {"paper-note.md", "paper-note.json"}
    if human_claim_ids:
        expected_paths.add("personal-insights.md")
    if paths.keys() != expected_paths:
        raise ValueError("artifacts: expected paper-note.md and paper-note.json; personal-insights.md requires confirmed human input")
    for path, artifact in paths.items():
        media_type = "application/json" if path.endswith(".json") else "text/markdown"
        if artifact["created_by_run_id"] != run["run_id"] or artifact["media_type"] != media_type:
            raise ValueError(f"{path}: invalid artifact media type or creation run")
        check_ids(artifact["evidence_ids"], evidence, path)
        check_ids(artifact["claim_ids"], claims, path)
        if path == "personal-insights.md" and set(artifact["claim_ids"]) != human_claim_ids:
            raise ValueError("personal-insights.md: expected confirmed human insight references")
        if output_directory is not None and not (output_directory / path).read_text(encoding="utf-8").strip():
            raise ValueError(f"{path}: expected nonempty artifact")

    for issue in bundle["issues"]:
        for field, index in (("document_id", documents), ("evidence_id", evidence), ("claim_id", claims)):
            if field in issue:
                check_ids([issue[field]], index, f"issues.{issue['code']}.{field}")
        if "locator" in issue and "document_id" in issue:
            check_locator(issue["locator"], documents[issue["document_id"]], f"issues.{issue['code']}.locator")
    if source is not None:
        check_source(bundle, source, documents, evidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("note", type=Path)
    parser.add_argument("--source-bundle", type=Path)
    parser.add_argument("--check-files", action="store_true")
    args = parser.parse_args()
    try:
        source = load_json(args.source_bundle) if args.source_bundle else None
        validate_note(load_json(args.note), source, args.note.parent if args.check_files else None)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Invalid paper note: {error}", file=sys.stderr)
        return 1
    print("Valid paper note structure and references")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
