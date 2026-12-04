"""Assemble a competition result from a checked research note and case fields."""

import argparse
from decimal import Decimal
import json
from pathlib import Path

from case_contract import CORE, complete, fields, load
from validate_note import numeric_tokens, validate_note

def read_object(path):
    data = load(path)
    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return data


def index_answer_evidence(case, supplied, claims, evidence, answer_links):
    """Bind named case answers to supporting evidence of already validated claims."""
    declared = fields(case)
    claims_by_id = {claim["claim_id"]: claim for claim in claims}
    evidence_by_id = {entry["evidence_id"]: entry.get("excerpt", {}).get("text", "") for entry in evidence}
    by_evidence = {}
    for field, references in answer_links.items():
        if field in CORE or field not in declared or supplied.get(field) is None:
            raise ValueError(f"Answer link needs a supplied case answer: {field}")
        if not isinstance(references, list) or not references or any(not isinstance(key, str) for key in references):
            raise ValueError(f"{field}: answer link requires a nonempty list of claim IDs")
        observed = set()
        for key in dict.fromkeys(references):
            claim = claims_by_id.get(key)
            if claim is None:
                raise ValueError(f"{field}: unknown claim {key}")
            support = [link["evidence_id"] for link in claim["evidence_links"] if link["relation"] == "support"]
            if not support or claim["epistemic_kind"] == "unverified_hypothesis":
                raise ValueError(f"{field}: claim {key} has no usable supporting evidence")
            observed.update(numeric_tokens(claim["statement"]) & numeric_tokens("\n".join(
                evidence_by_id[evidence_id] for evidence_id in support)))
            for evidence_id in dict.fromkeys(support):
                by_evidence.setdefault(evidence_id, []).append({"field": field, "claim_id": key})
        value = supplied[field]
        direct_values = value if isinstance(value, list) else [value]
        if direct_values and all(type(item) in {int, float} for item in direct_values):
            if {Decimal(str(item)) for item in direct_values} - observed:
                raise ValueError(f"{field}: direct numeric answer is absent from linked claims and supporting excerpts")
    return by_evidence


def assemble(case, note, supplied, *, note_dir=None, source=None, answer_links=None):
    validate_note(note, source=source, output_directory=note_dir)
    case_id = case["case_id"]
    sources = [
        {
            "evidence_id": entry["evidence_id"],
            "document_id": entry["document_id"],
            "locator": entry["locator"],
            "quote": entry.get("excerpt", {}).get("text"),
            "claim_ids": [claim["claim_id"] for claim in note["claims"]
                          if any(link["evidence_id"] == entry["evidence_id"]
                                 for link in claim["evidence_links"])],
        }
        for entry in note["evidence"]
    ]
    if answer_links:
        linked = index_answer_evidence(case, supplied, note["claims"], note["evidence"], answer_links)
        for entry in sources:
            if entry["evidence_id"] in linked:
                entry["answer_links"] = linked[entry["evidence_id"]]
    status = {"succeeded": "success", "partial": "partial", "failed": "failed"}[note["run"]["status"]]
    result = {
        "case_id": case_id,
        "status": status,
        "status_reason": note["run"]["scope"],
        "sources": sources,
        "uncertainty": [*note["issues"], *supplied.get("uncertainty", [])],
        "not_reported": [*note.get("not_reported", []), *supplied.get("not_reported", [])],
        "change_records": [
            {"field": "status", "from": note["run"]["status"], "to": status,
             "reason": "Mapped note run status to case result."}
        ],
    }
    result.update({
        "documents": note["documents"],
        "sections": note["note"]["sections"],
        "claims": note["claims"],
        "evidence": note["evidence"],
        "note": note["note"],
        "limitations": note.get("limitations", []),
    })
    protected = {"documents", "sections", "claims", "evidence", "note", "sources"}
    overridden = protected & supplied.keys()
    if overridden:
        raise ValueError("supplied fields cannot override checked note content: " +
                         ", ".join(sorted(overridden)))
    values = {name: value for name, value in supplied.items() if name not in {"uncertainty", "not_reported"}}
    return complete(case, result, values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("note", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fields", type=Path)
    parser.add_argument("--source-bundle", type=Path)
    parser.add_argument("--answer-links", type=Path, help="JSON object mapping case answer fields to claim IDs")
    args = parser.parse_args()
    try:
        inputs = [path for path in (args.case, args.note, args.fields, args.source_bundle, args.answer_links) if path]
        if str(args.output.resolve()).casefold() in {str(path.resolve()).casefold() for path in inputs}:
            raise ValueError("output must differ from every input file")
        case = read_object(args.case)
        note = read_object(args.note)
        supplied = read_object(args.fields) if args.fields else {}
        source = read_object(args.source_bundle) if args.source_bundle else None
        links = read_object(args.answer_links) if args.answer_links else None
        result = assemble(case, note, supplied, note_dir=args.note.parent, source=source, answer_links=links)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (KeyError, TypeError, ValueError, OSError) as error:
        parser.exit(2, f"Could not assemble case result: {error}\n")


if __name__ == "__main__":
    main()
