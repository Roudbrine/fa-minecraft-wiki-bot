import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import redirect_bot

base_dir = Path(__file__).resolve().parent
creds = json.loads((base_dir / "credentials.json").read_text(encoding="utf-8"))
client = redirect_bot.MediaWikiClient()
client.login(creds["username"], creds["password"])

res = client.request(
    {
        "action": "query",
        "titles": "مدیاویکی:Fandomdesktop.css",
        "prop": "revisions",
        "rvprop": "content|timestamp",
        "format": "json",
    },
    method="GET",
)
page = next(iter(res["query"]["pages"].values()))
rev = page["revisions"][0]
orig = rev["*"]
ts = rev["timestamp"]

old = """/* Stone background for the sticky wiki navigation */
.fandom-sticky-header {
\tbackground-color: var(--theme-sticky-nav-background-color);
\tbackground-image:
\t\tlinear-gradient(0deg, rgba(var(--theme-accent-color--rgb), 0.15) 0%, rgba(0, 0, 0, 0.25) 50%),
\t\turl(https://static.wikia.nocookie.net/minecraft_gamepedia/images/c/c9/Dark_background_stone.png/revision/latest?format=original);
\tbackground-size: auto, 40px;
}"""

new = """/* Stone background for the sticky wiki navigation */
.fandom-sticky-header {
\tbackground-color: var(--theme-sticky-nav-background-color);
\tbackground-image:
\t\tlinear-gradient(0deg, rgba(var(--theme-accent-color--rgb), 0.12) 0%, rgba(0, 0, 0, 0.48) 100%),
\t\turl(https://static.wikia.nocookie.net/minecraft_gamepedia/images/8/81/Light_background_stone.png/revision/latest?format=original);
\tbackground-size: auto, 40px;
}
.community-navigation__identity {
\tgap: 6px;
}
.community-navigation__menu-button {
\torder: -1;
}
.community-navigation__identity:not(:has(img))::before {
\tcontent: "";
\tdisplay: block;
\twidth: 32px;
\theight: 32px;
\tflex-shrink: 0;
\torder: 0;
\tbackground: url(https://static.wikia.nocookie.net/minecraft_gamepedia/images/3/39/Site-community-image/revision/latest?format=original) center / contain no-repeat;
}
.community-navigation__identity-text {
\torder: 1;
}"""

assert orig.count(old) == 1, "old block not found"
updated = orig.replace(old, new, 1)

edit_res = client.request(
    {
        "action": "edit",
        "title": "مدیاویکی:Fandomdesktop.css",
        "text": updated,
        "basetimestamp": ts,
        "summary": "شفاف‌تر کردن طرح سنگ نوار چسبان و افزودن لوگوی ویکی در کنار نام ویکی",
        "token": client.refresh_csrf_token(),
        "format": "json",
    }
)
print("Edited Fandomdesktop.css:", edit_res["edit"]["result"], "newrevid:", edit_res["edit"].get("newrevid"))
