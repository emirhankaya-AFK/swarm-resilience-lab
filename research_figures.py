"""Deterministically render a vector figure from the recorded CI summary."""
import json
from pathlib import Path
def render(d):
    groups=[("Fixed goals",180,[d["scale"]["planner"]["summary"]["policies"][p]["successes"] for p in ("cbs","priority")]),("Missions",240,[d["scale"]["mission"]["summary"]["policies"][p]["successes"] for p in ("cbs","priority","stop")])]
    parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 300" role="img" aria-label="Recorded solved-case proportions"><rect width="640" height="300" fill="#f7fafc"/><text x="24" y="30" font-family="sans-serif" font-size="19" fill="#14263a">Frozen V2: solved cases / attempts</text>']
    y=58
    for label,total,values in groups:
        parts.append(f'<text x="24" y="{y}" font-family="sans-serif" font-size="14" font-weight="bold">{label}</text>');y+=16
        for p,n,color in zip(("CBS","Priority","Stop-all"),values,("#157b75","#486b96","#9b6255")):
            parts.append(f'<text x="24" y="{y+15}" font-family="sans-serif" font-size="13">{p}</text><rect x="125" y="{y}" width="400" height="18" fill="#e0e6ed"/><rect x="125" y="{y}" width="{400*n/total:.4f}" height="18" fill="{color}"/><text x="535" y="{y+14}" font-family="sans-serif" font-size="13">{n}/{total}</text>');y+=28
        y+=10
    parts.append('<text x="24" y="284" font-family="sans-serif" font-size="11">Run 49167959275; bounded search and wall deadline; all attempts retained.</text></svg>')
    return "".join(parts)+"\n"
if __name__=="__main__":
    p=Path("docs/evidence");(p/"results.svg").write_text(render(json.loads((p/"verified-summary.json").read_text())))
