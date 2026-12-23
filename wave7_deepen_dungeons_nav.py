"""Wave 7: Deepen Minecraft Dungeons navbar subpages with full clickable tables of published Wave 6 Dungeons pages."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
sys.path.insert(0, str(BOT_DIR))

from redirect_bot import MediaWikiClient  # noqa: E402
import wave6_universal_builder as w6  # noqa: E402


def build_dungeons_hub_updates() -> dict[str, str]:
    cats = json.loads((SCRATCH / "en_wave6_categories.json").read_text(encoding="utf-8"))
    published = set(json.loads((SCRATCH / "progress_wave6_7.json").read_text(encoding="utf-8"))) if (SCRATCH / "progress_wave6_7.json").exists() else set()

    def links_for_cat(cat_key: str) -> list[str]:
        out: list[str] = []
        for en_t in cats.get(cat_key, []):
            if not en_t.startswith("Minecraft Dungeons:"):
                continue
            fa_t, _, _ = w6.resolve_wave6_title(en_t)
            if fa_t in published:
                out.append(fa_t)
        return sorted(dict.fromkeys(out))

    armor_links = links_for_cat("Category:Minecraft Dungeons armor")
    artifact_links = links_for_cat("Category:Minecraft Dungeons artifacts")
    ench_links = links_for_cat("Category:Minecraft Dungeons enchantments")
    all_dungeons = links_for_cat("Category:Minecraft Dungeons")

    def format_grid(items: list[str], title_col: str) -> str:
        if not items:
            return ""
        rows = "\n".join(f"|-\n| {i} || [[{p}]]" for i, p in enumerate(items, 1))
        return (
            '{| class="wikitable sortable" style="width:100%;"\n'
            f"! # !! {title_col}\n"
            f"{rows}\n"
            "|}"
        )

    updates: dict[str, str] = {}
    if armor_links:
        updates["ماینکرفت دانجنز:زره"] = (
            "'''زره‌ها''' (به انگلیسی: Armor) در ''[[ماینکرفت دانجنز]]'' علاوه بر افزایش نوار جان (Health)، ویژگی‌های غیرفعال منحصربه‌فردی مانند کاهش زمان انتظار [[ماینکرفت دانجنز:مصنوع|مصنوعات]]، افزایش آسیب جادویی، تولید [[ماینکرفت دانجنز:ارواح|روح]] بیشتر یا مقاومت در برابر ضربه ارائه می‌دهند.<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Minecraft_Dungeons:Armor|title=Minecraft Dungeons:Armor|website=Minecraft Wiki (Fandom)}}</ref><ref>{{Cite web|url=https://www.minecraft.net/en-us/about-dungeons|title=About Minecraft Dungeons|publisher=Mojang Studios|website=Minecraft.net}}</ref>\n\n"
            f"== فهرست زره‌های ثبت‌شده در ویکی ({len(armor_links)} مورد) ==\n"
            f"{format_grid(armor_links, 'نام صفحهٔ زره')}\n\n"
            "== منابع ==\n{{Reflist}}\n\n"
            "[[Category:ماینکرفت دانجنز]]\n[[en:Minecraft Dungeons:Armor]]\n"
        )
    if artifact_links:
        updates["ماینکرفت دانجنز:مصنوع"] = (
            "'''مصنوعات''' (به انگلیسی: Artifacts) تجهیزات جادویی فعال‌شدنی در ''[[ماینکرفت دانجنز]]'' هستند؛ بازیکن می‌تواند هم‌زمان '''۳ مصنوع''' را در نوار خود مجهز کند.<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Minecraft_Dungeons:Artifact|title=Minecraft Dungeons:Artifact|website=Minecraft Wiki (Fandom)}}</ref><ref>{{Cite web|url=https://www.minecraft.net/en-us/about-dungeons|title=About Minecraft Dungeons|publisher=Mojang Studios|website=Minecraft.net}}</ref>\n\n"
            f"== فهرست مصنوعات ثبت‌شده در ویکی ({len(artifact_links)} مورد) ==\n"
            f"{format_grid(artifact_links, 'نام صفحهٔ مصنوع')}\n\n"
            "== منابع ==\n{{Reflist}}\n\n"
            "[[Category:ماینکرفت دانجنز]]\n[[en:Minecraft Dungeons:Artifact]]\n"
        )
    if ench_links:
        updates["ماینکرفت دانجنز:انچنت کردن"] = (
            "'''افسونگری در ماینکرفت دانجنز''' برخلاف بازی اصلی از طریق سطح تجربه و [[ماینکرفت دانجنز:سطح یک تجربه|امتیاز افسون (Enchantment Points)]] انجام می‌شود. هر سلاح و زره می‌تواند تا ۳ جایگاه تصادفی داشته باشد و تجهیزات زرین (Gilded) یک افسون چهارم داخلی نیز دارند.<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Minecraft_Dungeons:Enchantment|title=Minecraft Dungeons:Enchantment|website=Minecraft Wiki (Fandom)}}</ref>\n\n"
            f"== فهرست کامل افسون‌های ماینکرفت دانجنز ({len(ench_links)} مورد) ==\n"
            f"{format_grid(ench_links, 'نام صفحهٔ افسون')}\n\n"
            "== منابع ==\n{{Reflist}}\n\n"
            "[[Category:ماینکرفت دانجنز]]\n[[en:Minecraft Dungeons:Enchantment]]\n"
        )
    if all_dungeons:
        updates["ماینکرفت دانجنز:آیتم"] = (
            "'''آیتم‌ها و تجهیزات در ماینکرفت دانجنز''' شامل [[ماینکرفت دانجنز:سلاح|سلاح‌ها]]، [[ماینکرفت دانجنز:زره|زره‌ها]]، [[ماینکرفت دانجنز:مصنوع|مصنوعات]]، [[ماینکرفت دانجنز:مصرفی|مواد مصرفی]] و [[ماینکرفت دانجنز:آرایشی|آرایشی]] هستند.<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Minecraft_Dungeons:Item|title=Minecraft Dungeons:Item|website=Minecraft Wiki (Fandom)}}</ref>\n\n"
            f"== فهرست کلی صفحات تخصصی ماینکرفت دانجنز ({len(all_dungeons)} مورد) ==\n"
            f"{format_grid(all_dungeons[:120], 'عنوان مقاله')}\n\n"
            "== منابع ==\n{{Reflist}}\n\n"
            "[[Category:ماینکرفت دانجنز]]\n[[en:Minecraft Dungeons:Item]]\n"
        )

    tut_links = sorted([p for p in published if p.startswith("آموزش‌ها/")])
    if tut_links:
        updates["آموزش‌ها"] = (
            "'''آموزش‌ها''' (به انگلیسی: Tutorials) مجموعهٔ جامع راهنماهای گام‌به‌گام برای بقا، ساخت مزارع خودکار، معدن‌کاری، مبارزه با باس‌ها و مهندسی رداستون در ''[[ماینکرفت]]'' است.<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Tutorials|title=Tutorials|website=Minecraft Wiki (Fandom)}}</ref><ref>{{Cite web|url=https://www.minecraft.net/en-us/minecraft-tips-for-beginners|title=Minecraft Tips for Beginners|publisher=Mojang Studios|website=Minecraft.net}}</ref>\n\n"
            "== محورهای کلیدی ==\n"
            "* [[راهنما|راهنمای شروع سریع]] • [[راهنمای کار با نسخه جاوا]] • [[راهنمای کار با نسخه بدراک]] • [[مدارهای رداستون]]\n\n"
            f"== فهرست کامل آموزش‌های منتشرشده ({len(tut_links)} راهنما) ==\n"
            f"{format_grid(tut_links, 'عنوان آموزش')}\n\n"
            "== منابع ==\n{{Reflist}}\n\n"
            "[[Category:آموزش‌ها]]\n[[en:Tutorials]]\n"
        )

    cmd_links = sorted([p for p in published if p.startswith("دستورها/")])
    if cmd_links:
        updates["دستورها"] = (
            "'''دستورها''' یا '''فرمان‌ها''' (به انگلیسی: Commands) عبارات متنی آغازشونده با <code>/</code> در [[نسخهٔ جاوا]] و [[نسخه بدراک]] برای مدیریت سرورها، قوانین جهان (<code>/gamerule</code>)، تله‌پورت، احضار موجودیت‌ها و ساخت نقشه‌های ماجراجویی هستند.<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Commands|title=Commands|website=Minecraft Wiki (Fandom)}}</ref><ref>{{Cite web|url=https://learn.microsoft.com/en-us/minecraft/creator/commands/|title=Minecraft Commands Documentation|publisher=Microsoft / Mojang Studios|website=Microsoft Learn}}</ref>\n\n"
            "== انتخاب‌گرهای هدف ==\n"
            "* <code>@p</code> (نزدیک‌ترین بازیکن) • <code>@a</code> (همهٔ بازیکنان) • <code>@r</code> (تصادفی) • <code>@e</code> (تمام موجودیت‌ها) • <code>@s</code> (اجراکننده)\n\n"
            f"== فهرست کامل صفحات تخصصی دستورها ({len(cmd_links)} دستور) ==\n"
            f"{format_grid(cmd_links, 'صفحهٔ دستور')}\n\n"
            "== منابع ==\n{{Reflist}}\n\n"
            "[[Category:دستورها]]\n[[en:Commands]]\n"
        )

    for t, b in updates.items():
        assert "بلاک" not in b and b.count("{{") == b.count("}}") and b.count("[[") == b.count("]]")
    return updates


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    updates = build_dungeons_hub_updates()
    if "--dry-run" in sys.argv:
        print(f"Wave 7 Dungeons Deepener DRY RUN OK: {len(updates)} hubs ready -> {list(updates.keys())}")
        for k, v in updates.items():
            print(f"  {k}: len={len(v)}")
        return

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    client = MediaWikiClient(timeout=120, retries=8)
    client.login(creds["username"], creds["password"])
    token = client.refresh_csrf_token()
    for title, body in updates.items():
        res = client.request({"action": "edit", "title": title, "text": body, "summary": "", "token": token, "format": "json"})
        print(f"Updated {title} -> {res.get('edit', {}).get('newrevid', 'ok')}", flush=True)
        time.sleep(0.3)
    print("WAVE 7 DUNGEONS HUBS UPDATED!", flush=True)


if __name__ == "__main__":
    main()
