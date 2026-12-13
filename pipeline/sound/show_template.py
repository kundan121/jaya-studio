"""Print the nodes, widget values and links of a ComfyUI UI-format workflow template (read-only helper, JAY-78)."""
import json
import sys

wf = json.load(open(sys.argv[1], encoding="utf-8"))
nodes = wf.get("nodes", [])
# subgraph templates keep their inner nodes under definitions.subgraphs
for sg in wf.get("definitions", {}).get("subgraphs", []):
    print("SUBGRAPH", sg.get("name"))
    nodes = nodes + sg.get("nodes", [])
for n in nodes:
    ins = [(i.get("name"), i.get("link")) for i in n.get("inputs", [])]
    print(n["id"], n["type"], n.get("widgets_values"), "inputs:", ins)
    for p in ("properties",):
        mods = n.get(p, {}).get("models")
        if mods:
            for m in mods:
                print("    model:", m.get("name"), m.get("url"), m.get("directory"))
links = wf.get("links", [])
for sg in wf.get("definitions", {}).get("subgraphs", []):
    links = links + sg.get("links", [])
for l in links:
    print("link", l)
