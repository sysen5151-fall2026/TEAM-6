"""Read an Innoslate XML export into plain dictionaries (entities, classes, relationships) for the Chapter 13 tables."""
import collections
import xml.etree.ElementTree as ET


def load(path):
    root = ET.parse(path).getroot()
    classes = {c.get("id"): c.findtext("name") for c in root.find("schema") if c.tag == "schemaClass"}
    relnames = {c.get("id"): c.findtext("name") for c in root.find("schema") if c.tag == "schemaRelation"}
    ents = {}
    for e in root.iter("entity"):
        ents[e.findtext("globalId")] = {"id": e.findtext("globalId"), "number": e.findtext("number") or "", "name": e.findtext("name") or "",
                             "class": classes.get(e.findtext("schemaClassId"), "?")}
    rels = []
    for r in root.iter("relationship"):
        s, t = r.findtext("sourceId"), r.findtext("targetId")
        if s in ents and t in ents:
            rels.append((s, relnames.get(r.findtext("schemaRelationId"), "?"), t))
    return ents, rels


def by_number(ents):
    out = collections.defaultdict(list)
    for e in ents.values():
        if e["number"]:
            out[e["number"]].append(e)
    return out
