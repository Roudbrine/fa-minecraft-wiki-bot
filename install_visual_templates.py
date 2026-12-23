import json
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\Users\Administrator\.gemini\antigravity\scratch\fandom-redirect-bot")
from redirect_bot import MediaWikiClient

SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

bundle = json.loads((SCRATCH / "en_templates_bundle2.json").read_text(encoding="utf-8"))

# Also localize {{Notice}} -> #REDIRECT [[الگو:Message box]], clean Template:Bug Mojira link, and add clean Cite / Link helpers
creds = json.loads(open(r"C:\Users\Administrator\.gemini\antigravity\scratch\fandom-redirect-bot\credentials.json", encoding="utf-8").read())
c = MediaWikiClient(timeout=60, retries=6)
c.login(creds["username"], creds["password"])
token = c.refresh_csrf_token()

install_map: dict[str, str] = {}
for title, content in bundle.items():
    if not content:
        continue
    # Map EN Template: -> FA Template: (MediaWiki auto-resolves Template: -> الگو:)
    if title == "Template:Notice":
        install_map[title] = "#REDIRECT [[الگو:Message box]]"
    else:
        install_map[title] = content

# Add clean Citation & Link wrappers missing on FA wiki
install_map.setdefault(
    "Template:Cite tweet",
    "<includeonly>{{Cite web|url=https://twitter.com/{{{user|notch}}}/status/{{{number|{{{1|}}}}}}|title={{{text|{{{title|توییت رسمی}}}}}}|author={{{author|{{{user|}}}}}}|date={{{date|}}}|website=X (Twitter)}}</includeonly>",
)
install_map.setdefault(
    "Template:Cite video",
    "<includeonly>{{Cite web|url={{{url|}}}|title={{{title|ویدیوی مرجع}}}|author={{{author|}}}|date={{{date|}}}|website={{{website|YouTube}}}}}</includeonly>",
)
install_map.setdefault(
    "Template:Cite book",
    "<includeonly><cite>{{#if:{{{author|}}}|{{{author}}}. }}''{{{title|کتاب مرجع}}}''{{#if:{{{publisher|}}}|. {{{publisher}}}}}{{#if:{{{year|}}}| ({{{year}}})}}.</cite></includeonly>",
)

print(f"Installing {len(install_map)} templates/modules onto FA wiki...", flush=True)
for idx, (t, txt) in enumerate(install_map.items(), 1):
    res = c.request({"action": "edit", "title": t, "text": txt, "summary": "", "token": token, "format": "json"})
    print(f"[{idx}/{len(install_map)}] {t} -> {res.get('edit', {}).get('newrevid', res.get('edit', {}).get('result', res))}", flush=True)
    time.sleep(0.25)

# Live parse test on سنگ روشنا crafting + sound table + notice + bug + reflist + blocks!
test_wikitext = """
{{Notice|این یک آزمون زندهٔ الگوها روی ویکی فارسی است.}}
{{Crafting
|showname=1|head=1
|B2=Glowstone Dust|C2=Glowstone Dust
|B3=Glowstone Dust|C3=Glowstone Dust
|Output=Glowstone
}}
{{Sound table|sound=Break|source=Blocks|subtitle=Block broken|id=block.glass.break|volume=1.0|pitch=0.8|distance=16}}
مثال اشکال: {{Bug|MC-123217}}<ref>{{Cite web|url=https://www.minecraft.net/en-us/article/block-week-glowstone|title=Block of the Week: Glowstone|website=Minecraft.net}}</ref>
{{Reflist}}
{{Blocks}}
"""
pr = c.request({"action": "parse", "title": "سنگ روشنا", "text": test_wikitext, "prop": "text", "format": "json", "formatversion": "2"}, method="GET")
html = pr.get("parse", {}).get("text", "")
print("\n=== LIVE PARSE TEST ===")
print("HTML LEN:", len(html))
for err_kw in ["خطای لوآ", "scribunto-error", "does not exist", "strong class=\"error\""]:
    if err_kw in html.lower():
        print("DETECTED WARNING/ERROR:", err_kw)
import re
for m in re.finditer(r"<strong class=\"error\"[^>]*>.*?</strong>", html):
    print("  ERR DETAILS:", m.group(0))
print("PREVIEW SNIPPET:", html[:800])
