"""Render the Markdown talk outline as a small offline HTML slide deck."""

# The embedded HTML, CSS, and JavaScript are kept together as one template.
# ruff: noqa: E501

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

from verified_too_early.config import ROOT

SOURCE = ROOT / "talk" / "slides.md"
OUTPUT = ROOT / "talk" / "slides.html"


def inline(text: str) -> str:
    safe = html.escape(text)
    safe = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", safe)
    safe = re.sub(r"`(.+?)`", r"<code>\1</code>", safe)
    return safe


def render_slide(block: str, index: int) -> str:
    notes: list[str] = []
    body: list[str] = []
    in_list = False
    for raw in block.strip().splitlines():
        line = raw.strip()
        if not line or line.startswith("---"):
            continue
        if line.startswith("Speaker note:"):
            notes.append(line.removeprefix("Speaker note:").strip())
            continue
        if in_list and not line.startswith("- "):
            body.append("</ul>")
            in_list = False
        image_match = re.fullmatch(r"!\[(.*?)\]\((.*?)\)", line)
        if image_match:
            alt, src = image_match.groups()
            body.append(
                f'<img class="figure" src="{html.escape(src, quote=True)}" alt="{html.escape(alt, quote=True)}">'
            )
        elif line.startswith("# "):
            body.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.startswith("## "):
            body.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("- "):
            if not in_list:
                body.append("<ul>")
                in_list = True
            body.append(f"<li>{inline(line[2:])}</li>")
        else:
            body.append(f"<p>{inline(line)}</p>")
    if in_list:
        body.append("</ul>")
    note_html = " ".join(html.escape(note) for note in notes)
    active = " active" if index == 0 else ""
    return (
        f'<section class="slide{active}" data-slide="{index}" aria-label="Slide {index + 1}">'
        + "".join(body)
        + f'<aside class="notes">{note_html}</aside></section>'
    )


def build() -> Path:
    text = SOURCE.read_text(encoding="utf-8")
    blocks = [part for part in re.split(r"(?m)^---\s*$", text) if part.strip()]
    blocks = [part for part in blocks if not part.lstrip().startswith("marp:")]
    sections = "\n".join(render_slide(block, i) for i, block in enumerate(blocks))
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Anytime Evidence and Scale Persistence</title>
<style>
:root {{ color-scheme: light; font: 24px/1.42 "Aptos", "Helvetica Neue", Arial, sans-serif; color:#17252b; background:#eef1f0; }}
* {{ box-sizing:border-box; }} body {{ margin:0; min-height:100vh; display:grid; place-items:center; }}
.slide {{ display:none; position:relative; width:min(100vw, 177.78vh); height:min(56.25vw, 100vh); padding:7vh 9vw 10vh; background:#fff; overflow:hidden; }}
.slide.active {{ display:flex; flex-direction:column; justify-content:center; gap:1.3vh; }}
h1 {{ font-size:clamp(2rem,5vw,4.1rem); line-height:1.08; max-width:16ch; letter-spacing:-.035em; color:#103e49; margin:0; }}
h2 {{ font-size:clamp(1.6rem,3.6vw,3rem); line-height:1.12; color:#103e49; letter-spacing:-.025em; margin:0 0 1vh; }}
p {{ max-width:60ch; margin:.25em 0; }} p:first-of-type {{ font-size:1.05em; }}
ul {{ margin:.3em 0; padding-left:1.2em; max-width:56ch; }} li {{ margin:.35em 0; }}
.figure {{ display:block; max-height:62vh; width:auto; max-width:82vw; object-fit:contain; margin:0 auto; }}
.notes {{ display:none; position:absolute; left:0; right:0; bottom:0; padding:1em 9vw; background:#103e49; color:white; font-size:.72em; }}
.show-notes .notes {{ display:block; }}
.counter {{ position:fixed; right:2vw; bottom:2vh; color:#52646a; font-size:14px; }}
code {{ background:#eef1f0; padding:.1em .25em; }}
</style></head><body><main>{sections}</main><div class="counter" aria-live="polite"></div>
<script>
const slides=[...document.querySelectorAll('.slide')];let index=0;let notes=false;
function show(){{slides.forEach((s,i)=>s.classList.toggle('active',i===index));document.querySelector('.counter').textContent=`${{index+1}} / ${{slides.length}}`;document.body.classList.toggle('show-notes',notes);}}
document.addEventListener('keydown',e=>{{if(['ArrowRight',' ','PageDown'].includes(e.key))index=Math.min(slides.length-1,index+1);else if(['ArrowLeft','PageUp'].includes(e.key))index=Math.max(0,index-1);else if(e.key.toLowerCase()==='n')notes=!notes;else return;show();}});show();
</script></body></html>"""
    OUTPUT.write_text(page, encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(ROOT)} ({len(blocks)} slides)")
    return OUTPUT


if __name__ == "__main__":
    build()
    sys.exit(0)
