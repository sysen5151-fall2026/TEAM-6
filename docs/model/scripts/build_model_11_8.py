"""Build Innoslate model 11.8 from the live export of ecocommute_11.7_newnew (3 December 2026).

    python -I docs/model/scripts/build_model_11_8.py

Reads  docs/model/EcoCommute_11.7_live_export_2026-12-03.xml (the full export of the live Innoslate project: model 11.7 plus the
       verification matrix VCRM.2 and the changes made for the final report)
Writes docs/model/EcoCommute_11.8_final.xml

Adds (nothing is removed except the empty shell UC.1.OFF1 that an unfinished diagram left in the live project):
  - UC.5 Plan a Trip without the Weather Forecast, six actions that model the off-nominal branch of UC.1/UC.3 in which the
    forecast does not arrive; it satisfies requirement 3.3.1.18 (the requirement was added to the live project in the same session);
  - UC.6 Plan a Trip with an Invalid Request, four actions that model the rejection of an invalid plan request; it satisfies 3.3.1.19;
  - the six input/outputs that join those actions.
Each parent action carries the same parallel-branch timeline as UC.1 (one branch per actor X.1, C.0, X.3), so that Innoslate
draws the action diagram of each with one lane per actor.
"""
import copy
import os
import random
import sys
import uuid
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.dirname(HERE)
SRC = os.path.join(MODEL_DIR, "EcoCommute_11.7_live_export_2026-12-03.xml")
OUT = os.path.join(MODEL_DIR, "EcoCommute_11.8_final.xml")
sys.path.insert(0, HERE)
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("build_model_10_9", os.path.join(HERE, "build_model_10_9.py"))
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)


def nid(parent_gid, tag):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, parent_gid + tag))


def serial_only(e):
    """The simulation data of a new action: its type only (no control structure copied from the template)."""
    sd = e.find("simulationData")
    for child in list(sd):
        if child.tag != "type":
            sd.remove(child)
    for tag in ("doubleAttribute", "durationAttribute"):
        for x in e.findall(tag):
            e.remove(x)


def timeline(parent, lanes):
    """lanes: list of (asset element, [action elements]) -> the parallel-branch timeline of UC.1's format."""
    gid = parent.findtext("globalId")
    sd = parent.find("simulationData")
    for old in sd.findall("controlStructure"):
        sd.remove(old)
    start = ET.SubElement(sd, "controlStructure", id=nid(gid, "start"))
    ET.SubElement(start, "type").text = "START"
    par = ET.SubElement(start, "successorStructure", id=nid(gid, "par"), group="true")
    ET.SubElement(par, "type").text = "PARALLEL"
    branch_ids = []
    for asset, _ in lanes:
        bid = nid(gid, "branch" + asset.findtext("globalId")).replace("-", "").upper()
        branch_ids.append(bid)
        ba = ET.SubElement(par, "branchAsset")
        ET.SubElement(ba, "branchId").text = bid
        ET.SubElement(ba, "assetGlobalId").text = asset.findtext("globalId")
    for (asset, steps), bid in zip(lanes, branch_ids):
        xb = ET.SubElement(par, "xmlBranch", id=bid)
        cs = ET.SubElement(xb, "controlStructure", id=nid(gid, "cs" + bid))
        tail = cs
        for k, step in enumerate(steps):
            if k == 0:
                ET.SubElement(cs, "entityGlobalId").text = step.findtext("globalId")
                ET.SubElement(cs, "type").text = "SERIAL"
            else:
                nxt = ET.SubElement(tail, "successorStructure", id=nid(gid, "s" + step.findtext("globalId")))
                ET.SubElement(nxt, "entityGlobalId").text = step.findtext("globalId")
                ET.SubElement(nxt, "type").text = "SERIAL"
                tail = nxt
    end = ET.SubElement(par, "successorStructure", id=nid(gid, "end"))
    ET.SubElement(end, "type").text = "END"


def build():
    m = base.Model(SRC)
    m.rng = random.Random(1108)
    db = m.db

    # remove the empty shell that an unfinished diagram left in the live project
    shell = m.find("UC.1.OFF1", "Action")
    g = shell.findtext("globalId")
    for r in list(db.findall("relationship")):
        if g in (r.findtext("sourceId"), r.findtext("targetId")):
            db.remove(r)
    db.remove(shell)
    m.by_gid.pop(g, None)

    t_child = m.find("UC.1.10", "Action")
    t_parent = m.find("UC.3", "Action")
    t_io = m.find("IO.20", "Input/Output")
    x1, c0, x3 = m.find("X.1", "Asset"), m.find("C.0", "Asset"), m.find("X.3", "Asset")
    uc0 = m.find("UC.0", "Action")
    r_weather = m.find("3.3.1.18", "Requirement")
    r_invalid = m.find("3.3.1.19", "Requirement")
    weather_query = m.find("", "Input/Output", "Weather Query")

    ios = {
        "plan_request": ("Plan Request", "The start place, destination place, vehicles and leaving time that the Commuter submits on the plan page."),
        "unavail": ("Forecast Unavailable Flag", "The mark that EcoCommute sets when no forecast arrives within 1 second of the weather query, or no forecast covers the trip hour."),
        "plan_result": ("Plan Result with Weather Notice", "The per-way comparison with its estimated CO2e and baseline difference, plus the statement that the weather rules were not applied."),
        "invalid": ("Invalid Plan Request", "A plan request with no start place, no destination place or a place that cannot be found."),
        "reason": ("Rejection Reason", "The reason a plan request is not accepted, for example the place that could not be found."),
        "message": ("Rejection Message", "The message shown to the Commuter that states the reason; no trip is stored."),
    }
    for key, (name, desc) in ios.items():
        number = ""  # the live project keeps input/outputs unnumbered in these scenarios
        m.add("io_" + key, t_io, number, name, f"<p>{desc}</p>")

    def action(key, template, number, name, desc):
        e = m.add(key, template, number, name, f"<p>{desc}</p>")
        serial_only(e)
        return e

    # ---- UC.5 -------------------------------------------------------------------------------------------------------------
    uc5 = action("UC.5", t_parent, "UC.5", "Plan a Trip without the Weather Forecast",
                 "Off-nominal branch of the plan path: Open-Meteo gives no answer, answers after the 1 second deadline or has no forecast for the trip hour. EcoCommute still compares the ways and says that the weather rules were not applied (requirement 3.3.1.18, risks TR.2 and TR.16).")
    steps5 = [
        ("UC.5.1", "Submit Plan Request", "The Commuter gives a start place, a destination place and the vehicles they have.", x1),
        ("UC.5.2", "Request Weather", "EcoCommute sends the weather query for the coarse start area and the leaving time.", c0),
        ("UC.5.3", "Withhold Forecast", "Open-Meteo gives no answer, answers after 1 second, or has no forecast for the trip hour.", x3),
        ("UC.5.4", "Flag Forecast Unavailable", "EcoCommute marks the forecast unavailable when the deadline passes and goes on without it.", c0),
        ("UC.5.5", "Compare Ways without Weather Rules", "EcoCommute compares every way by distance, time, estimated CO2e and baseline difference and applies only the rules that need no weather.", c0),
        ("UC.5.6", "Review Plan Result", "The Commuter reads the comparison and the statement that the weather rules were not applied.", x1),
    ]
    acts5 = {}
    for n, name, desc, asset in steps5:
        acts5[n] = action(n, t_child, n, name, desc)
        m.link(n, "decomposes", uc5)
        m.link(n, "performed by", asset)
    m.link("UC.5", "performed by", x1)
    m.link("UC.5", "performed by", c0)
    m.link("UC.5", "performed by", x3)
    m.link("UC.5", "decomposes", uc0)
    m.link("UC.5.1", "generates", m.ref("io_plan_request"))
    m.link("UC.5.2", "receives", m.ref("io_plan_request"))
    m.link("UC.5.2", "generates", weather_query)
    m.link("UC.5.3", "receives", weather_query)
    m.link("UC.5.4", "generates", m.ref("io_unavail"))
    m.link("UC.5.5", "receives", m.ref("io_unavail"))
    m.link("UC.5.5", "generates", m.ref("io_plan_result"))
    m.link("UC.5.6", "receives", m.ref("io_plan_result"))
    for n in ("UC.5", "UC.5.1", "UC.5.2", "UC.5.3", "UC.5.4", "UC.5.5", "UC.5.6"):
        m.link(n, "satisfies", r_weather)
    for k in ("plan_request", "unavail", "plan_result"):
        m.link(m.ref("io_" + k), "satisfies", r_weather)
    timeline(uc5, [(x1, [acts5["UC.5.1"], acts5["UC.5.6"]]), (c0, [acts5["UC.5.2"], acts5["UC.5.4"], acts5["UC.5.5"]]), (x3, [acts5["UC.5.3"]])])

    # ---- UC.6 -------------------------------------------------------------------------------------------------------------
    uc6 = action("UC.6", t_parent, "UC.6", "Plan a Trip with an Invalid Request",
                 "Off-nominal branch of the plan path: the request has no start place, no destination place or a place that cannot be found. EcoCommute rejects it, shows the reason and stores no trip (requirement 3.3.1.19).")
    steps6 = [
        ("UC.6.1", "Submit Invalid Plan Request", "The Commuter submits a request with a missing or unknown place.", x1),
        ("UC.6.2", "Check Plan Request", "EcoCommute checks the start and the destination and finds the fault.", c0),
        ("UC.6.3", "Reject Plan Request", "EcoCommute rejects the request, keeps no trip and states the reason.", c0),
        ("UC.6.4", "Review Rejection Message", "The Commuter reads the reason and corrects the request.", x1),
    ]
    acts6 = {}
    for n, name, desc, asset in steps6:
        acts6[n] = action(n, t_child, n, name, desc)
        m.link(n, "decomposes", uc6)
        m.link(n, "performed by", asset)
    m.link("UC.6", "performed by", x1)
    m.link("UC.6", "performed by", c0)
    m.link("UC.6", "decomposes", uc0)
    m.link("UC.6.1", "generates", m.ref("io_invalid"))
    m.link("UC.6.2", "receives", m.ref("io_invalid"))
    m.link("UC.6.2", "generates", m.ref("io_reason"))
    m.link("UC.6.3", "receives", m.ref("io_reason"))
    m.link("UC.6.3", "generates", m.ref("io_message"))
    m.link("UC.6.4", "receives", m.ref("io_message"))
    for n in ("UC.6", "UC.6.1", "UC.6.2", "UC.6.3", "UC.6.4"):
        m.link(n, "satisfies", r_invalid)
    for k in ("invalid", "reason", "message"):
        m.link(m.ref("io_" + k), "satisfies", r_invalid)
    timeline(uc6, [(x1, [acts6["UC.6.1"], acts6["UC.6.4"]]), (c0, [acts6["UC.6.2"], acts6["UC.6.3"]])])

    m.tree.write(OUT, encoding="utf-8", xml_declaration=True)
    return m


if __name__ == "__main__":
    m = build()
    cn = m.cls_name
    n = len(m.db.findall("entity"))
    print("entities", n, "relationships", len(m.db.findall("relationship")), "->", OUT)
