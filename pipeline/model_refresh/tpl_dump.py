"""Print node types and widget values of ComfyUI UI-format templates (incl. subgraphs). usage: tpl_dump.py name [...]"""
import json, os, sys
T = r'D:\studio_media\envs\comfy\Lib\site-packages\comfyui_workflow_templates_json\templates'
SKIP = {'Note', 'MarkdownNote', 'Reroute', 'PreviewImage'}
def dump(nodes, ind=''):
    for n in sorted(nodes, key=lambda n: n.get('order', 0)):
        if n.get('type') in SKIP: continue
        if n.get('mode') == 4: continue  # bypassed
        w = n.get('widgets_values')
        print(f"{ind}{n['id']} {n.get('type')}: {json.dumps(w, ensure_ascii=True)[:300]}")
for name in sys.argv[1:]:
    wf = json.load(open(os.path.join(T, name + '.json'), encoding='utf-8'))
    print('#####', name)
    dump(wf.get('nodes', []))
    for sg in wf.get('definitions', {}).get('subgraphs', []):
        print('  -- subgraph', sg.get('name'))
        dump(sg.get('nodes', []), '    ')
