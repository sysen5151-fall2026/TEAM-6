"""Model quality check for an Innoslate XML export: the checks the Chapter 14 rubric names, run on the whole project.

    python docs/ch14/verify/model_quality.py docs/model/EcoCommute_11.7_C14_verification.xml [--out docs/ch14/data/model_quality.json]

Innoslate's own Intelligence dashboard is the authoritative quality report and the team runs it on the imported model
(screenshot in docs/ch14/innoslate/). This script is the file-level counterpart that can be re-run by anyone with the XML, and it
adds the checks Intelligence does not make for this project: every relationship has its inverse, every verification
requirement verifies a requirement that exists and has a method label, every Test Case verifies a requirement.

Checks, each a list of findings:
  unnamed          entities whose name is empty
  duplicates       two entities of one class with the same name (ignoring case), or two with the same number in one class
  broken_traces    a relationship whose end is missing, or whose inverse relationship is missing, or a Requirement `traced to` a
                   Requirement that does not trace back
  orphans          Requirements (leaf level) with no `traced from` and no `satisfied by` and no `decomposes`, i.e. attached to nothing
  unverified       requirements with no verification requirement and no Test Case (coverage, reported not judged)
  vr_missing_method / vr_missing_link / tc_missing_link   the Chapter 14 additions
"""
import argparse
import collections
import json
import sys
import xml.etree.ElementTree as ET


def check(path):
    root = ET.parse(path).getroot()
    schema = root.find("schema")
    cls = {c.get("id"): c.findtext("name") for c in schema if c.tag == "schemaClass"}
    rel = {c.get("id"): c for c in schema if c.tag == "schemaRelation"}
    relname = {k: v.findtext("name") for k, v in rel.items()}
    inverse = {k: v.findtext("inverseRelationId") for k, v in rel.items()}
    labels = {l.get("id"): l.findtext("name") for l in root.find("labels")}
    db = root.find("database")
    ents = {}
    for e in db.findall("entity"):
        ents[e.findtext("globalId")] = {"gid": e.findtext("globalId"), "number": e.findtext("number") or "", "name": (e.findtext("name") or "").strip(),
                                        "class": cls.get(e.findtext("schemaClassId"), "?"), "labels": [labels.get(x.text) for x in e.findall("labelId")]}
    rels = [(r.findtext("sourceId"), r.findtext("schemaRelationId"), r.findtext("targetId")) for r in db.findall("relationship")]
    relset = set(rels)
    out = {"entities": len(ents), "relationships": len(rels), "by_class": dict(collections.Counter(e["class"] for e in ents.values()))}

    out["unnamed"] = [f"{e['class']} {e['number']}" for e in ents.values() if not e["name"]]
    seen = collections.defaultdict(list)
    seen_num = collections.defaultdict(list)
    for e in ents.values():
        seen[(e["class"], e["name"].lower())].append(e)
        if e["number"]:
            seen_num[(e["class"], e["number"])].append(e)
    out["duplicates"] = [{"kind": "name", "class": k[0], "name": k[1], "numbers": [x["number"] for x in v]} for k, v in seen.items() if k[1] and len(v) > 1]
    out["duplicates"] += [{"kind": "number", "class": k[0], "number": k[1], "names": [x["name"] for x in v]} for k, v in seen_num.items() if len(v) > 1]

    def family(number):
        """The part of the numbering that says which view or level an entity belongs to: 3 / 4 / 5 for requirement levels, UC / F / OP / K for
        use cases, functions, operations and interfaces, t.1 / t.2 for the two simulation scenarios, '' for unnumbered conduits."""
        parts = number.split(".")
        if parts[0] == "t":
            return ".".join(parts[:2])
        return parts[0]

    for d in out["duplicates"]:
        nums = d.get("numbers") or []
        d["by_design"] = d["kind"] == "name" and len({family(n) for n in nums}) == len(nums)  # every copy sits in a different level or view

    broken = []
    for s, r, t in rels:
        if s not in ents or t not in ents:
            broken.append({"why": "end missing", "source": s, "target": t})
        elif inverse.get(r) and (t, inverse[r], s) not in relset:
            broken.append({"why": "inverse missing", "source": ents[s]["number"] or ents[s]["name"], "relation": relname.get(r), "target": ents[t]["number"] or ents[t]["name"]})
    out["broken_traces"] = broken

    has = collections.defaultdict(set)
    for s, r, t in rels:
        if s in ents:
            has[s].add(relname.get(r))
    reqs = [e for e in ents.values() if e["class"] == "Requirement"]
    parents = {t for s, r, t in rels if relname.get(r) == "decomposes" and t in ents}
    orphans = []
    for e in reqs:
        h = has[e["gid"]]
        if e["gid"] in parents:
            continue  # a heading of the document, not a leaf requirement
        if not (h & {"traced from", "satisfied by", "decomposes", "traced to", "verifies", "verified by"}):
            orphans.append(e["number"] + " " + e["name"])
    out["orphans"] = orphans

    verified = set()
    for s, r, t in rels:
        if relname.get(r) == "verifies" and t in ents and s in ents:
            verified.add(t)
    # a requirement is covered when a test case or verification requirement verifies it or traces to it
    vr = [e for e in reqs if e["number"].startswith("6.") and e["number"].count(".") == 1]
    vr_ids = {e["gid"] for e in vr}
    covered = set(verified)
    for s, r, t in rels:
        if relname.get(r) == "traced to" and t in vr_ids and s in ents:
            covered.add(s)
    leaf = [e for e in reqs if e["gid"] not in parents and not e["number"].startswith("6.")]
    out["unverified"] = {"leaf_requirements": len(leaf), "covered": sum(e["gid"] in covered for e in leaf),
                         "uncovered_numbers": [e["number"] for e in leaf if e["gid"] not in covered]}

    method = {"Test", "Analysis", "Demonstration", "Inspection", "Modeling & Simulation"}
    out["vr_missing_method"] = [e["number"] for e in vr if not (set(e["labels"]) & method)]
    traced_from = collections.defaultdict(list)
    for s, r, t in rels:
        if relname.get(r) == "traced to" and t in vr_ids and s in ents:
            traced_from[t].append(ents[s]["number"])
    out["vr_missing_link"] = [e["number"] for e in vr if not traced_from[e["gid"]]]
    tcs = [e for e in ents.values() if e["class"] == "Test Case"]
    verifies_of = collections.defaultdict(list)
    for s, r, t in rels:
        if relname.get(r) == "verifies" and s in ents and t in ents:
            verifies_of[s].append(ents[t]["number"])
    out["tc_missing_link"] = [e["number"] for e in tcs if not verifies_of[e["gid"]]]
    out["verification"] = {"verification_requirements": len(vr), "test_cases": len(tcs),
                           "vr_to_requirement": {e["number"]: traced_from[e["gid"]] for e in vr}, "tc_to_requirements": {e["number"]: verifies_of[e["gid"]] for e in tcs}}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("xml")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    res = check(a.xml)
    print("duplicates by design (same name at different levels or views):", sum(d["by_design"] for d in res["duplicates"]), "| not by design:", sum(not d["by_design"] for d in res["duplicates"]))
    for k in ("unnamed", "duplicates", "broken_traces", "orphans", "vr_missing_method", "vr_missing_link", "tc_missing_link"):
        print(f"{k:20s} {len(res[k])}")
    print("coverage:", {k: v for k, v in res["unverified"].items() if k != "uncovered_numbers"})
    if a.out:
        json.dump(res, open(a.out, "w"), indent=1)
