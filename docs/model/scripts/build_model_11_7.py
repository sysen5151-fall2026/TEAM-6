"""Build Innoslate model 11.7 from 11.6: the verification, validation and transition model of Chapter 14, and the as-built reconciliation.

    python docs/model/scripts/build_model_11_7.py

Reads  docs/model/EcoCommute_11.6_C13_integration.xml, docs/ch14/build/criteria14.py (the eight verification requirements and the
test cases) and docs/ch14/data/verification_results.json (the results).  Writes docs/model/EcoCommute_11.7_C14_verification.xml.

Adds (nothing of 11.6 is removed; no name, number or class of an existing entity changes, and no requirement is reworded):
  - requirement 6 Verification Requirements and its eight children 6.1 to 6.8, each carrying ONE verification method label of
    Innoslate (Test, Analysis, Demonstration, Inspection, Modeling & Simulation), traced from the requirement it verifies (traced to),
    with the success criterion, the reason for the method and the result in the Rationale;
  - the Test Suite TS.1 (Artifact, label Test Suite) and eleven Test Cases TC.1 to TC.11 (Set Up, Expected Result, Actual Result and
    Status recorded from the run), each `verifies` the verification requirements it supports and the requirement itself (a test
    case may verify several requirements and a requirement may have several test cases);
  - the Verification Cross-Reference Matrix VCRM.1 (Artifact, label Matrix), which relates to every verification requirement and
    whose text is the matrix generated from this model (docs/ch14/build/build_report.py reads the same relationships);
  - the model quality report QR.1 (Artifact, label Report);
  - decision records DEC.2 onwards (Statement) for the non-conformances and the as-built baseline;
  - on every entity that divergence record DR-nn names as stale, a closing paragraph 'As built (Chapter 14): ...' after the
    paragraph of Chapter 13.
"""
import copy
import importlib.util
import json
import os
import random
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(MODEL_DIR))
SRC = os.path.join(MODEL_DIR, "EcoCommute_11.6_C13_integration.xml")
OUT = os.path.join(MODEL_DIR, "EcoCommute_11.7_C14_verification.xml")
sys.path.insert(0, os.path.join(ROOT, "docs", "ch14", "build"))
import criteria14 as C  # noqa: E402
import data14 as D14  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


b116 = _load("build_model_11_6")
b116.base.INVERSE.update({"verifies": "verified by", "verified by": "verifies", "sourced by": "source of", "source of": "sourced by"})  # the inverse pair 11.6 did not need
esc = b116.esc


def label_id(root, cls_name, name):
    cls = {c.get("id"): c.findtext("name") for c in root.find("schema") if c.tag == "schemaClass"}
    hits = [l.get("id") for l in root.find("labels") if l.findtext("name") == name and cls.get(l.findtext("schemaClassId")) == cls_name]
    if len(hits) != 1:
        raise SystemExit(f"label {cls_name}/{name}: {len(hits)} found")
    return hits[0]


def set_label(e, lid):
    for old in e.findall("labelId"):
        e.remove(old)
    el = ET.Element("labelId")
    el.text = lid
    e.insert(list(e).index(e.find("simulationData")), el)  # after the attributes, before simulationData (the import schema is a fixed sequence)


def plain_sim(e):
    """A simulationData block without the control structure copied from another action (its ids must not repeat)."""
    for tag in ("doubleAttribute", "durationAttribute"):  # the Action's own values: Innoslate's import rejects them in front of the Test Case's strings
        for x in e.findall(tag):
            e.remove(x)
    sd = e.find("simulationData")
    for child in list(sd):
        if child.tag != "type":
            sd.remove(child)


def add_string_attr(e, prop_id, value):
    a = ET.Element("stringAttribute", {"schemaPropertyId": prop_id})
    ET.SubElement(a, "value").text = value
    e.insert(list(e).index(e.find("simulationData")), a)


def build(results=None):
    results = results or D14.results()
    m = b116.Model(SRC)
    m.rng = random.Random(1170)
    root = m.root
    schema = root.find("schema")
    tc_class = next(c for c in schema if c.tag == "schemaClass" and c.findtext("name") == "Test Case")
    props = {p.findtext("name"): p.get("id") for p in tc_class.findall("schemaProperty")}
    t_req = m.find("3.4.2.1", "Requirement")
    t_action = m.find("UC.1.5", "Action")
    t_stmt = m.find("DEC.1", "Statement")
    t_art = next(e for e in m.db.findall("entity") if m.cls(e) == "Artifact" and e.findtext("number") == "")
    lab_method = {name: label_id(root, "Requirement", name) for name in ("Test", "Analysis", "Demonstration", "Inspection", "Modeling & Simulation")}
    lab_suite, lab_matrix, lab_report, lab_plan = (label_id(root, "Artifact", n) for n in ("Test Suite", "Matrix", "Report", "Test Plan Document"))
    req = lambda n: m.find(n, "Requirement")  # noqa: E731

    def artifact(key, number, name, text, lid):
        e = m.add(key, t_art, number, name, text)
        for tag in ("metadata", "imageId"):
            for x in e.findall(tag):
                e.remove(x)
        set_label(e, lid)
        return e

    # ---- 6 Verification Requirements ---------------------------------------------------------------------------
    parent = m.add("6", t_req, "6", "Verification Requirements",
                   "<p>The verification requirements of Chapter 14: one per verification activity family, each verifying one requirement of the four types "
                   "(stakeholder, system functional, system non-functional, system specification) that two stakeholder needs trace through. The method of each is its label.</p>",
                   attrs={"Rationale": "Heading of the verification requirements 6.1 to 6.8 (Chapter 14); each child states what it verifies, its method, success criterion and result."})
    for e in parent.findall("qualityAttribute"):
        pass
    vr = {}
    for v in C.VRS:
        res = D14.vr_result(results, v)
        rationale = ("Verifies: %s %s (%s)\nMethod: %s\nSuccess criterion (written before the results): %s\nWhy this method: %s\nResult: %s\nVerification activities: %s"
                     % (v["verifies"], D14.req_name(v["verifies"]), C.TYPES[v["rtype"]], v["method"], v["criterion"], v["why"], res["text"], ", ".join(v["activities"])))
        e = m.add("vr" + v["number"], t_req, v["number"], v["name"], "<p>%s</p>" % esc(v["statement"]),
                  attrs={"Rationale": rationale, "Status": "Approved" if res["verdict"] == "met" else "In Review"})
        set_label(e, lab_method[v["method"]])
        vr[v["number"]] = e
        m.link(e, "decomposes", parent)
        m.link(req(v["verifies"]), "traced to", e)

    # ---- Test Suite and Test Cases ----------------------------------------------------------------------------
    suite = artifact("ts1", "TS.1", "EcoCommute verification test suite",
                     "<p>The Test Suite of Chapter 14: Test Cases TC.1 to TC.11, each traced (verifies) to the requirements it supports, with the set-up, the expected result written "
                     "before the run, the actual result and the status after it. Source of every number: docs/ch14/data/verification_results.json.</p>", lab_suite)
    cases = {}
    for a in C.ACTIVITIES:
        res = D14.activity_result(results, a["id"])
        e = copy.deepcopy(t_action)
        e.set("id", str(m.next_id))
        m.next_id += 1
        e.find("name").text = a["name"]
        e.find("description").text = "<p>%s: %s</p>" % (esc(a["kind"]), esc(a["setup"]))
        e.find("number").text = a["id"]
        e.find("globalId").text = m.gid()
        e.find("createdOn").text = e.find("modifiedOn").text = m.now
        e.find("schemaClassId").text = tc_class.get("id")
        plain_sim(e)
        add_string_attr(e, props["Set Up"], a["setup"])
        add_string_attr(e, props["Expected Result"], a["expected"])
        add_string_attr(e, props["Actual Result"], res["text"])
        add_string_attr(e, props["Status"], res["status"])
        m.new["tc" + a["id"]] = e
        m.db.insert(len(m.db.findall("entity")), e)
        cases[a["id"]] = e
        m.link(e, "sourced by", suite)  # Innoslate drops a Test Case "related to" an Artifact on import; "sourced by" is the pinned Artifact link of an Action
        for number in a["verifies"]:
            m.link(e, "verifies", vr[number])
            m.link(e, "verifies", req(D14.VRS_BY_NUMBER[number]["verifies"]))
        for number in C.ACTIVITY_VERIFIES_REQ.get(a["id"], []):
            m.link(e, "verifies", req(number))

    # ---- the Test Plan -----------------------------------------------------------------------------------------
    plan = artifact("tp1", "TP.1", "EcoCommute verification test plan",
                    "<p>The verification strategy of Chapter 14: the eight verification requirements 6.1 to 6.8 (one method label each), the success criteria written and hashed before any run (docs/ch14/build/criteria14.py), the enabling systems (the product as a grader starts it, Ollama with qwen2.5:1.5b, live Open-Meteo and OpenRouteService, the TCAT index, the Chapter 10 simulation), "
                    "the order of the activities TC.1 to TC.11 and the rule for a non-conformance: correct the product and re-run, or leave it open; never reword the requirement.</p>", lab_plan)
    m.link(plan, "relates", suite)
    for e in vr.values():
        m.link(plan, "relates", e)

    # ---- the VCRM (the text is generated from the relationships just made) ----------------------------------------
    rows = D14.vcrm_rows(results)
    table = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % tuple(esc(str(c)) for c in r) for r in rows)
    vcrm = artifact("vcrm", "VCRM.1", "Verification Cross-Reference Matrix",
                    "<p>Generated from model 11.7 by docs/ch14/build/build_report.py: one row per verification requirement with the requirement it verifies, the method, the success criterion, the verification activities (Test Cases) and the result.</p>"
                    "<table><tr><th>VR</th><th>Verifies</th><th>Method</th><th>Success criterion (short)</th><th>Activities</th><th>Result</th></tr>%s</table>" % table, lab_matrix)
    for e in vr.values():
        m.link(vcrm, "relates", e)
    m.link(vcrm, "relates", suite)

    # ---- quality report ----------------------------------------------------------------------------------------
    qr = artifact("qr", "QR.1", "Model quality report (file-level checks)",
                  "<p>%s</p>" % esc(D14.quality_text()), lab_report)
    m.link(qr, "relates", suite)
    m.link(qr, "relates", vcrm)

    # ---- decision records ----------------------------------------------------------------------------------------
    for number, name, text, relates in D14.decisions(results):
        e = m.add(number, t_stmt, number, name, "<p>%s</p>" % esc(text))
        for r in relates:
            try:
                m.link(e, "relates", m.find(r))
            except SystemExit:
                raise
        m.link(e, "relates", vcrm)

    # ---- as-built paragraphs on every entity Chapter 13 marked stale ---------------------------------------------
    n = 0
    for rid, numbers in b116.STALE.items():
        for num in numbers:
            b116.annotate(m.find(num), "As built (Chapter 14, %s): %s" % (rid, D14.AS_BUILT[rid]))
            n += 1
    ET.indent(m.tree, space="    ")
    m.tree.write(OUT, encoding="utf-8", xml_declaration=False)
    return m, n, len(vr), len(cases)


if __name__ == "__main__":
    mm, n, nv, nc = build()
    print("verification requirements:", nv, "| test cases:", nc, "| as-built annotations:", n)
    print("wrote", OUT)
