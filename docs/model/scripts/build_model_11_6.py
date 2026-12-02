"""Build Innoslate model 11.6 from 11.5: the integration sequence of Chapter 13 as an action diagram, the local model server X.8,
the divergence annotations and the stub annotations.

    python docs/model/scripts/build_model_11_6.py

Reads  docs/model/EcoCommute_11.5_C11-C12_analysis_risk.xml  and  docs/ch13/build/data13.py (the single source of the report's tables)
Writes docs/model/EcoCommute_11.6_C13_integration.xml

Adds (nothing of 11.5 is removed; no name, number or class changes):
  - Asset X.8 Local Model Server (Ollama with qwen2.5:1.5b), related to C.4 and to the risks and requirement it bears on, and a
    Conduit I-08 between C.4 and X.8 that transfers the Explanation Prompt and the Model Reply;
  - the parent action INT (Integrate EcoCommute) and its nine children INT.1 to INT.9 in a serial timeline. Each child is performed by
    its assets (mechanisms), generates its outputs and receives its inputs as triggers; each satisfies the requirement it demonstrates;
    existing input/outputs are reused by name, the others are new and each satisfies a requirement;
  - on the entities each divergence record names as stale, a closing paragraph 'Divergence DR-nn: ...' in the description (the original
    text is kept in front of it), and on the stubbed use cases and functions a closing paragraph 'Implementation status: ...'.
Durations of INT.n are nominal (1 second): the integration steps are not simulated; the timeline is there to show the order.
Not yet imported in this form: the assistant cannot sign in to Innoslate.
"""
import importlib.util
import os
import random
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(MODEL_DIR))
SRC = os.path.join(MODEL_DIR, "EcoCommute_11.5_C11-C12_analysis_risk.xml")
OUT = os.path.join(MODEL_DIR, "EcoCommute_11.6_C13_integration.xml")
sys.path.insert(0, os.path.join(ROOT, "docs", "ch13", "build"))
import data13 as D  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


base = _load("build_model_10_9")
b114 = _load("build_model_11_4")

# requirement each integration step demonstrates (so that no action is left satisfying nothing)
STEP_REQS = {"INT.1": ["2.1.11"], "INT.2": ["2.1.10"], "INT.3": ["2.1.15", "2.1.17"], "INT.4": ["2.1.4", "2.4.1"], "INT.5": ["2.1.2"],
             "INT.6": ["2.1.1"], "INT.7": ["2.1.2", "2.1.12"], "INT.8": ["2.1.10"], "INT.9": ["3.4.2.1"]}
IO_REQ = {"Calculated Comparison": "2.1.10", "Explanation Prompt": "2.1.10", "Model Reply": "2.1.10", "Checked Explanation": "2.1.10",
          "Transit Feed File": "2.1.15", "Bus Schedule Index": "2.1.15", "Account Record": "2.1.17", "Weather Query": "2.1.4",
          "Commute Plan": "2.1.2", "Plan Page": "2.1.1", "Trip Record": "2.1.12", "Wrong Model Reply": "2.1.10",
          "Contained Explanation": "2.1.10", "Load Result": "3.4.2.1"}
# the entities each divergence record names as stale, by number
STALE = {
    "DR-01": ["UC.1.2", "UC.1.3", "UC.1.4", "F.2.1"], "DR-02": ["C.4", "UC.1.11", "TR.4"], "DR-03": ["X.5", "TR.19", "TR.21"],
    "DR-04": ["IO.2", "UC.1.10", "F.2.5"], "DR-05": ["IO.4", "IO.5", "F.2.2.3", "C.0.2.3"], "DR-06": ["F.2.2.1", "C.0.2.1", "IO.6", "X.4"],
    "DR-07": ["SIM.1", "AL.A", "DEC.1"], "DR-08": ["X.6", "TR.11"], "DR-09": ["UC.2", "F.2.7", "C.0.7", "X.2", "OP.3"],
    "DR-10": ["X.5", "F.6", "F.2.0", "OP.1", "OP.2", "OP.4"], "DR-11": ["UC.1.9", "F.2.4"], "DR-12": ["1.5.3", "2.1.9", "2.5.3"], "DR-13": ["UC.3"],
}


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Model(base.Model):
    """_write_rel also accepts a relation name the schema defines but no pair of these classes uses yet."""

    def __init__(self, path):
        super().__init__(path)
        self.by_name = {c.findtext("name"): c.get("id") for c in self.root.find("schema") if c.tag == "schemaRelation"}

    def _write_rel(self, a, name, b):
        key = (self.cls(a), name, self.cls(b))
        if key not in self.rel_ids:
            self.rel_ids[key] = self.by_name[name]
        super()._write_rel(a, name, b)


def annotate(e, text):
    d = e.find("description")
    d.text = (d.text or "") + "<p>%s</p>" % esc(text)


def build():
    m = Model(SRC)
    m.rng = random.Random(1160)
    t_action = m.find("UC.1.5", "Action")
    t_io = next(e for e in m.db.findall("entity") if m.cls(e) == "Input/Output" and e.findtext("number") == "IO.12")
    t_asset = m.find("X.3", "Asset")
    t_conduit = next(e for e in m.db.findall("entity") if m.cls(e) == "Conduit")
    asset = lambda n: m.find(n, "Asset")  # noqa: E731
    req = lambda n: m.find(n, "Requirement")  # noqa: E731

    # ---- X.8 and the conduit I-08 ---------------------------------------------------------------------------
    x8 = m.add("X.8", t_asset, "X.8", "Local Model Server",
               "<p>External system on the same machine as the product: Ollama 0.40.19 serving qwen2.5:1.5b (Q4_K_M, 986 MB, Apache License 2.0) over HTTP on the loopback address "
               "(POST /api/generate). It was not in the model before Chapter 13. C.4 may ask it to rephrase a calculated comparison; the text is shown only if the guardrail accepts it "
               "(ADR 0011, ADR 0013). Appears in the context diagram of the Universe (0) next to X.1 to X.7, joined to C.0 by the conduit I-08.0. Failure modes measured in Chapter 13: first call slower than the 2 s budget (loading), unavailable, a reply that is well formed but wrong.</p>")
    m.link(x8, "decomposes", asset("0"))   # like X.1 to X.7: X.8 appears in the context diagram of the Universe
    ctx = m.add("I-08.0", t_conduit, "I-08.0", "Model request and reply",
                "<p>Context-level view of I-08: EcoCommute (C.0) asks the Local Model Server (X.8) to rephrase a calculated comparison and receives the reply, which the guardrail then checks.</p>")
    m.link(ctx, "connects to", asset("C.0"))
    m.link(ctx, "connects to", x8)
    m.link(x8, "relates", asset("C.4"))
    m.link(x8, "relates", req("2.1.10"))
    for r in ("TR.4", "TR.17", "TR.19", "TR.20", "TR.21"):
        m.link(x8, "relates", m.find(r, "Risk"))
    io = {}

    def get_io(name):
        hits = [e for e in m.db.findall("entity") if m.cls(e) == "Input/Output" and e.findtext("name").strip() == name]
        if hits:
            return hits[0]
        if name not in io:
            io[name] = m.add("io:" + name, t_io, "", name, "<p>Input/output of the Chapter 13 integration sequence INT.</p>")
        return io[name]

    cond = m.add("I-08", t_conduit, "I-08", "C.4 to Local Model Server (I-08)",
                 "<p>HTTP POST /api/generate on loopback, JSON. Verified in Chapter 13: format, timing (median 207 to 228 ms over three runs against 2,000 ms), error and absence (template fallback, 60 s circuit breaker, non-loopback host refused), "
                 "responsibility (client owns the timeout and shape check, guardrail owns the content check) and the well-formed-but-wrong case (13 of 13 contained).</p>")
    m.link(cond, "connects to", asset("C.4"))
    m.link(cond, "connects to", x8)
    m.link(cond, "transfers", get_io("Explanation Prompt"))
    m.link(cond, "transfers", get_io("Model Reply"))
    m.link(ctx, "transfers", get_io("Explanation Prompt"))
    m.link(ctx, "transfers", get_io("Model Reply"))
    m.link(ctx, "satisfies", req("2.1.10"))
    m.link(cond, "satisfies", req("2.1.10"))

    # ---- INT action diagram --------------------------------------------------------------------------------
    parent = m.add("INT", t_action, "INT", "Integrate EcoCommute",
                   "<p>The Chapter 13 integration sequence INT.1 to INT.9 (risk-ordered thread integration, hybrid incremental). INT.1 exercises the highest-risk interface, "
                   "I-05, first with every other component stubbed. Each step is performed by the assets it brings (mechanisms), receives the inputs the previous steps generated and generates "
                   "its outputs. Durations are nominal; the order is the content. Source: docs/ch13/build/data13.py (SEQUENCE).</p>")
    b114.set_duration(parent, seconds=0)
    for r in ("2.1.2", "2.1.10", "3.4.2.1"):
        m.link(parent, "satisfies", req(r))
    kids = []
    for sid, name, assets, ins, outs, ifs, stub in D.SEQUENCE:
        kid = m.add(sid, t_action, sid, name, "<p>Interfaces exercised: %s. Stubbed or absent at this step: %s.</p>" % (esc(ifs), esc(stub)))
        b114.set_duration(kid, seconds=1)
        b114.fresh_sim(kid)
        for r in STEP_REQS[sid]:
            m.link(kid, "satisfies", req(r))
        m.link(kid, "decomposes", parent)
        for a in assets:
            m.link(kid, "performed by", asset(a))
        kids.append(kid)
    for (sid, name, assets, ins, outs, ifs, stub), kid in zip(D.SEQUENCE, kids):
        for o in outs:
            m.link(kid, "generates", get_io(o))
    for (sid, name, assets, ins, outs, ifs, stub), kid in zip(D.SEQUENCE, kids):
        for i in ins:
            b114.link_trigger(m, kid, get_io(i))
    for name, rn in IO_REQ.items():
        if name in io:
            m.link(io[name], "satisfies", req(rn))
    b114.fresh_sim(parent, [(k.findtext("globalId"), k.findtext("number")) for k in kids], parent.findtext("globalId"))

    # ---- divergence and stub annotations -------------------------------------------------------------------
    dr = {x[0]: x for x in D.DIVERGENCES}
    count = 0
    for rid, numbers in STALE.items():
        for n in numbers:
            e = m.find(n)
            annotate(e, "Divergence %s (Chapter 13, ADR %s): %s. Treat this entity as stale where it differs from the built product." % (rid, dr[rid][5], dr[rid][1]))
            count += 1
    for n, nm, state in D.STUBS:
        annotate(m.find(n), "Implementation status (Chapter 13): %s." % state)
    ET.indent(m.tree, space="    ")
    m.tree.write(OUT, encoding="utf-8", xml_declaration=False)
    return m, io, count


if __name__ == "__main__":
    mm, made, n = build()
    print("new input/outputs:", len(made), sorted(made), "| stale annotations:", n, "| stub annotations:", len(D.STUBS))
    print("wrote", OUT)
