import json
import sys
from pathlib import Path

sys.path.insert(0, r"C:\Users\Administrator\.gemini\antigravity\scratch\fandom-redirect-bot")
import redirect_bot

creds = json.loads(
    Path(r"C:\Users\Administrator\.gemini\antigravity\scratch\fandom-redirect-bot\credentials.json").read_text(encoding="utf-8")
)
c = redirect_bot.MediaWikiClient()
c.login(creds["username"], creds["password"])

titles = [
    "ماینکرفت", "میزکار", "الوار", "شن", "خاک", "سنگ", "قلوه‌سنگ", "بلوک چمن",
    "آبسیدین", "سنگ بستر", "هوا", "آب", "گدازه", "آتش", "فانوس دریایی", "سنگ روشنا",
    "پیستون", "شیشه", "تخته", "پله", "نردبان", "تاک", "مایعات", "کدری", "نور",
    "آیتم", "موجودیت", "سنگ معدن", "انفجار", "مدل", "بسته‌های منابع",
    "Template:Infobox block", "Template:Blocks", "Template:Environment", "Template:Item",
    "الگو:جعبه اطلاعات بلوک",
    "Crafting Table", "Stone", "Dirt", "Air", "Entity", "Item", "Light", "Opacity",
    "Water", "Lava", "Bedrock", "Obsidian", "Sand", "Grass Block",
]
res = c.request({"action": "query", "titles": "|".join(titles), "prop": "info", "format": "json"}, method="GET")
for pg in res["query"]["pages"].values():
    print(f"{pg['title']} | missing={'missing' in pg} | redirect={'redirect' in pg}")
