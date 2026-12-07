"""Monster Lookup checks, run by tools/smoke_test.py after the shared tests.

run(page, base, check): page is a fresh Playwright page (desktop size), base the site URL,
check(cond, message) records a pass or a failure.
"""
import re



def fx_names(page):
    """names in the initiative tracker, in turn order, without the "Turn" badge"""
    return [re.sub(r"^turn\s+", "", n.split("\n")[0].strip(), flags=re.I) for n in page.locator("#fxList .fx-name").all_inner_texts()]


def count_text(page):
    return page.locator("#count").inner_text()


def load(page, url):
    page.goto(url, wait_until="load")
    page.wait_for_selector("#list .card", timeout=10000)
    page.wait_for_timeout(200)


def run(page, base, check):
    # both editions load in full
    load(page, base + "?ed=2014")
    check(count_text(page) == "325 creatures", f"2014 shows 325 creatures (got {count_text(page)!r})")
    check(page.locator("#list .card").count() == 325, "2014 list renders 325 cards")
    load(page, base + "?ed=2024")
    check(count_text(page) == "331 creatures", f"2024 shows 331 creatures (got {count_text(page)!r})")

    # the CR chart renders bars for the edition
    bars = page.locator("#crChart svg .plot-bar").count()
    check(bars >= 20, f"creatures-by-CR chart draws its bars (found {bars} bars)")

    # a CR filter narrows the list, every card is in range, and the link keeps it
    page.select_option("#crMin", "5")
    page.wait_for_timeout(200)
    crs = page.locator("#list .card .cr").all_inner_texts()
    nums = [eval(c.replace("CR ", "")) for c in crs]
    check(0 < len(nums) < 331, f"CR 5+ narrows the 2024 list ({len(nums)} creatures)")
    check(all(n >= 5 for n in nums), "every card shown with CR 5+ is CR 5 or higher")
    check("crmin=5" in page.url, f"the link keeps the CR filter ({page.url})")

    # filters from a link: 2024 fiends, the type picker shows it as filtered
    load(page, base + "?ed=2024&t=Fiend")
    check(count_text(page).startswith("29 of 331"), f"?t=Fiend gives the 29 fiends of 2024 (got {count_text(page)!r})")
    check(page.locator('details[data-facet="type"].filtered').count() == 1, "the Type picker shows it is filtered")

    # 2024 Tiny sizes come through (Open5e says Small; 5e-bits fixes it)
    load(page, base + "?ed=2024&q=cat")
    meta = page.locator('#list .card[data-id="cat"] .meta').inner_text()
    check(meta.startswith("Tiny Beast"), f"2024 Cat is Tiny ({meta!r})")
    load(page, base + "?ed=2024&q=bandit")
    meta = page.locator('#list .card[data-id="bandit"] .meta').inner_text()
    check(meta.startswith("Medium or Small Humanoid"), f"2024 Bandit is Medium or Small ({meta!r})")

    # a stat block opens from its link, in the right edition, with its legendary actions
    load(page, base + "?ed=2014&m=adult-red-dragon")
    page.wait_for_selector("#detail[open]", timeout=5000)
    check(page.locator("#dTitle").inner_text() == "Adult Red Dragon", "?m=adult-red-dragon opens its stat block")
    body = page.locator("#dBody").inner_text()
    check("Challenge 17 (18,000 XP)" in body, "2014 stat block shows Challenge 17 (18,000 XP)")
    check("can take 3 legendary actions" in body, "2014 stat block has the legendary action intro")
    page.locator('[data-ed-tab="2024"]').click()
    body = page.locator("#dBody").inner_text()
    check("or 20,000 in lair" in body and "3 (4 in Lair)" in body, "2024 tab shows lair XP and legendary uses")

    # closing the stat block clears it from the link
    page.locator("#closeDlg").click()
    page.wait_for_timeout(200)
    check(not page.locator("#detail").evaluate("d => d.open"), "the close button closes the stat block")
    check("m=" not in page.url, f"closing removes ?m= from the link ({page.url})")

    # stars are saved and "Starred only" shows just them
    page.locator('#list [data-fav="adult-red-dragon"]').click()
    page.wait_for_timeout(100)
    check(page.evaluate("JSON.parse(localStorage.getItem('mon.favs')||'{}')['adult-red-dragon'] === true"), "a star is saved in localStorage")
    page.locator("#favOnly").check()
    page.wait_for_timeout(200)
    check(page.locator("#list .card").count() == 1, "Starred only shows the one starred creature")
    page.evaluate("localStorage.removeItem('mon.favs')")

    # XP by CR stays in the data for an encounter builder
    xp = page.evaluate("fetch('data/monsters.json').then(r => r.json()).then(d => d.xpByCr)")
    check(isinstance(xp, dict) and xp.get("1/4") == 50 and xp.get("30") == 155000, "data keeps XP by CR")

    # encounter builder: add two creatures, set the party, check the XP and the difficulty in both editions
    page.evaluate("localStorage.removeItem('dnd.encounter'); localStorage.removeItem('dnd.party')")
    load(page, base + "?ed=2024")
    page.locator('#list [data-add="troll"]').click()
    page.locator('#list [data-add="ogre"]').click()
    page.wait_for_timeout(100)
    check(page.locator("#encounter").evaluate("d => d.open"), "adding a creature opens the encounter builder")
    check(page.locator("#encList li").count() == 2, "the encounter lists the two creatures")
    page.locator('[data-enc-g="n"]').fill("4"); page.locator('[data-enc-g="n"]').dispatch_event("change")
    page.locator('[data-enc-g="lvl"]').fill("5"); page.locator('[data-enc-g="lvl"]').dispatch_event("change")
    page.wait_for_timeout(100)
    check(page.locator("#encTotal").inner_text() == "2,250", f"Troll + Ogre is 2,250 XP (got {page.locator('#encTotal').inner_text()!r})")
    verdict = page.locator("#encVerdict").inner_text()
    check(verdict.startswith("Moderate for 4 level-5 characters"), f"2024: Moderate for 4 level-5 characters ({verdict!r})")
    page.locator('[data-ed="2014"]').click()
    page.wait_for_timeout(150)
    verdict = page.locator("#encVerdict").inner_text()
    check(page.locator("#encAdj").inner_text() == "3,375" and verdict.startswith("Hard for 4 level-5"),
          f"2014: x1.5 for two creatures gives 3,375 adjusted XP, Hard ({verdict!r})")
    page.locator('[data-enc="inc"][data-id="ogre"]').click()
    page.wait_for_timeout(100)
    check(page.locator("#encTotal").inner_text() == "2,700", "the + button adds a second ogre")
    saved = page.evaluate("JSON.parse(localStorage.getItem('dnd.encounter')).list")
    check(saved == [{"id": "troll", "n": 1}, {"id": "ogre", "n": 2}], f"the encounter is saved in dnd.encounter ({saved})")
    link = page.evaluate("MonEncounter.link()")
    check("#encounter&c=troll:1,ogre:2&p=4x5" in link, f"the encounter link carries creatures and party ({link})")

    # the link opens it in a fresh browser; the stat block adds to it too
    page.evaluate("localStorage.removeItem('dnd.encounter')")
    load(page, link)
    page.wait_for_timeout(200)
    check(page.locator("#encList li").count() == 2 and page.locator("#encTotal").inner_text() == "2,700", "an encounter link loads the encounter")
    check(not page.locator("#encNote").inner_text().strip(), "an empty encounter takes the link without asking")
    page.locator('#list .card[data-id="goblin"] .card-open').click()
    page.wait_for_selector("#detail[open]", timeout=5000)
    check(page.locator("#dBody .dsb").count() == 1, "the stat block is drawn by the shared statblock.js")
    page.locator("#dBody [data-add]").click()
    page.locator("#closeDlg").click()
    page.wait_for_timeout(100)
    check(page.locator("#encList li").count() == 3, "Add to encounter in the stat block adds the creature")
    page.locator("#encClear").click()
    check(page.locator("#encList li").count() == 0, "Clear empties the encounter")
    page.locator('[data-enc="undo"]').click()
    check(page.locator("#encList li").count() == 3, "Undo brings it back")

    page.evaluate("localStorage.removeItem('dnd.encounter')")

    # custom creatures: kept in this browser, count toward XP, edit and delete
    page.on("dialog", lambda d: d.accept())
    page.evaluate("['dnd.encounter', 'dnd.encounter.fight', 'mon.custom'].forEach(k => localStorage.removeItem(k))")
    load(page, base + "?ed=2024")
    page.locator('#list [data-add="ogre"]').click()
    page.locator('[data-enc="inc"][data-id="ogre"]').click()
    page.locator("#cuSec > summary").click()
    check("kept in this browser only" in page.locator("#cuSec").inner_text(), "the custom creature form says it stays in this browser")
    page.locator('#cuForm [name="cname"]').fill("Bog Hag")
    page.locator('#cuForm [name="cr"]').select_option("3")
    page.locator('#cuForm [name="ac"]').fill("15")
    page.locator('#cuForm [name="hp"]').fill("60")
    page.locator('#cuForm [name="init"]').fill("2")
    page.locator("#cuSave").click()
    check(page.locator("#cuList li").count() == 1, "a custom creature is saved")
    page.locator("#cuList [data-add]").click()
    page.wait_for_timeout(100)
    check(page.locator("#encTotal").inner_text() == "1,600", f"a CR 3 custom creature adds 700 XP (2 ogres + it = 1,600; got {page.locator('#encTotal').inner_text()!r})")
    page.locator("#cuList [data-cu-edit]").click()
    page.locator('#cuForm [name="hp"]').fill("75")
    page.locator("#cuSave").click()
    check("HP 75" in page.locator("#cuList").inner_text(), "a custom creature can be edited")
    link = page.evaluate("MonEncounter.link()")
    check("&x=" in link and "Bog%20Hag" in link, "the encounter link carries the custom creature")

    # initiative tracker: one row per copy, turns and rounds, damage, defeated creatures are skipped, conditions, reload
    page.locator("#fxStart").click()
    page.wait_for_timeout(150)
    rows = page.locator("#fxList .fx")
    check(rows.count() == 3, f"Start fight gives every copy its own row ({rows.count()})")
    check(page.locator("#fxList .fx.cur").count() == 1 and "Round 1" in page.locator("#fxRound").inner_text(), "the fight starts in round 1 with one creature's turn")
    names = [n.split("\n")[0] for n in page.locator("#fxList .fx-name").all_inner_texts()]
    page.evaluate("""() => { const k = MonFight.order().map(x => x.k);   // fixed order for the test: Hag 20, Ogre 1 15, Ogre 2 10
        const f = JSON.parse(localStorage.getItem('dnd.encounter.fight'));
        f.list.forEach(x => { x.init = x.name === 'Bog Hag' ? 20 : x.name === 'Ogre 1' ? 15 : 10; }); f.cur = f.list.find(x => x.name === 'Bog Hag').k; f.round = 1;
        localStorage.setItem('dnd.encounter.fight', JSON.stringify(f)); }""")
    load(page, base + "?ed=2024")
    check(page.locator("#fxList .fx").count() == 3 and "Bog Hag's turn" in page.locator("#fxRound").inner_text(), "a reload keeps the fight")
    order = fx_names(page)
    check(order == ["Bog Hag", "Ogre 1", "Ogre 2"], f"turn order follows initiative ({order})")
    o1 = page.locator("#fxList .fx").nth(1).get_attribute("data-fx-row")
    page.locator(f'[data-fx-amt="{o1}"]').fill("200")
    page.locator(f'[data-fx="dmg"][data-k="{o1}"]').click()
    check("dead" in (page.locator(f'[data-fx-row="{o1}"]').get_attribute("class") or "") and page.locator(f'[data-fx-hp="{o1}"]').input_value() == "0", "damage to 0 HP marks a creature defeated")
    page.locator('[data-fx="next"]').click()
    check("Ogre 2's turn" in page.locator("#fxRound").inner_text(), "Next turn skips the defeated creature")
    page.locator('[data-fx="next"]').click()
    check("Round 2" in page.locator("#fxRound").inner_text(), "after the last creature the round goes up")
    hag = page.locator("#fxList .fx").nth(0).get_attribute("data-fx-row")
    page.locator(f'[data-fx-cond="{hag}"]').select_option("prone")
    chip = page.locator(f'[data-fx-row="{hag}"] .fx-chip a')
    check(chip.count() == 1 and chip.get_attribute("href").endswith("dnd-rules/#prone"), "a condition chip links to the Rules Reference")

    # the party joins the fight with a typed initiative
    page.evaluate("DndChar.save({name: 'Test Fighter', ed: '2024', classes: [{cls: 'fighter', lvl: 5}], ab: [16, 14, 14, 10, 12, 8]}, 'dnd-monsters')")
    page.locator('[data-fx="party"]').click()
    page.locator("#fxPartyList [data-pc-init]").first.fill("17")
    page.locator('[data-fx="padd"]').click()
    order = fx_names(page)
    check(order[:2] == ["Bog Hag", "Test Fighter character"] and page.locator("#fxList .fx.pc").count() == 1, f"Add the party puts a character in turn order ({order})")
    page.locator('[data-fx="end"]').click()
    check(page.evaluate("localStorage.getItem('dnd.encounter.fight')") is None and page.locator("#fxStart").count() == 1, "End fight clears the tracker")
    page.evaluate("document.querySelector('#cuSec').open = true")
    page.locator("#cuList [data-cu-del]").click()
    check(page.locator("#cuList li").count() == 0 and page.locator("#encList li").count() == 1, "deleting a custom creature also takes it out of the encounter")
    page.evaluate("['dnd.encounter', 'dnd.encounter.fight', 'mon.custom', 'dnd.characters'].forEach(k => localStorage.removeItem(k))")

    # dice and links (STYLE 6k): spell names in italics, rollable attacks, the type filters the list, the dice tray
    load(page, base + "?ed=2014&m=archmage")
    page.wait_for_selector("#detail[open]", timeout=5000)
    spells = page.locator("#dBody .dsb i").all_inner_texts()
    check("mage armor" in spells and "time stop" in spells, f"spell lists are in italics, so they link to the Spell Planner ({spells[:4]})")
    page.wait_for_timeout(400)
    n = page.locator("#dBody .dd-roll").count()
    check(n >= 10, f"the stat block has rollable numbers ({n})")
    page.locator("#dBody [data-tfilter]").click()
    page.wait_for_timeout(150)
    check("t=Humanoid" in page.url and not page.locator("#detail").evaluate("d => d.open"), "the creature type in a stat block filters the list by type")
    page.locator("#diceBtn").click()
    page.wait_for_timeout(150)
    check(page.locator(".dd-tray:not([hidden])").count() == 1, "the Dice roller button opens the shared dice tray")

    # Sources bar (shared sources.js v2.0, STYLE 6n): std on by default; facts, OGL and CC BY third-party opt in
    page.evaluate("Object.keys(localStorage).filter(k => k.startsWith('dnd.lic.') || k === 'mon.ob').forEach(k => localStorage.removeItem(k))")
    load(page, base + "?ed=2014")
    boxes = page.locator("#licCtl input[data-lic]").evaluate_all("l => l.map(i => [i.dataset.lic, i.checked])")
    check(dict(boxes) == {"std": True, "facts": False, "ogl": False, "third": False}, f"Sources bar: Standard on, facts/OGL/third-party off by default ({boxes})")
    check(page.locator("#licCtl .lic-n").count() == 4 and "2,631" in page.locator("#licCtl").inner_text(), "each source class shows its count")
    n_std = page.locator("#list .card").count()
    check(page.locator("#list .card .lic-badge.lic-std").count() == n_std and page.locator("#list .card .tag.book").count() == 0, f"default list: SRD only, each with an SRD badge ({n_std})")
    ogl_reqs = []
    page.on("request", lambda r: ogl_reqs.append(r.url) if "lic-ogl" in r.url else None)
    page.wait_for_timeout(200)
    check(not ogl_reqs, "the OGL file is not fetched until OGL is ticked")
    page.locator("#licCtl input[data-lic=facts]").check()
    page.wait_for_timeout(300)
    n_facts = page.locator("#list .card").count()
    check(n_facts > 1000 and "lic=std.facts" in page.url, f"Official, facts only adds the other-book creatures ({n_facts} cards, link keeps it)")
    page.locator("#licCtl input[data-lic=ogl]").check()
    page.wait_for_function("document.querySelectorAll('#list .card .lic-badge.lic-ogl').length > 2000", timeout=15000)
    n_ogl = page.locator("#list .card .lic-badge.lic-ogl").count()
    check(n_ogl == 2631 and ogl_reqs, f"OGL loads on demand and adds 2,631 third-party stat blocks ({n_ogl})")
    page.locator("#licCtl input[data-lic=std]").uncheck()
    page.locator("#licCtl input[data-lic=facts]").uncheck()
    page.wait_for_timeout(300)
    check(page.locator("#list .card .lic-badge.lic-std, #list .card .lic-badge.lic-facts").count() == 0 and page.locator("#list .card").count() == 2631, "unticking Standard and facts leaves only the OGL creatures")
    page.locator("#licCtl input[data-lic=ogl]").uncheck()
    page.locator("#licCtl input[data-lic=third]").check()
    page.wait_for_function("document.querySelectorAll('#list .card .lic-badge.lic-third').length > 300", timeout=15000)
    check(page.locator("#list .card").count() == 499, "Third-party (CC BY / ORC) alone lists its 499 creatures (Black Flag SRD and Level Up A5e)")
    # an OGL stat block: full text, its book, the OGL credit; the Credits dialog has the OGL and Section 15
    load(page, base + "?ed=2014&lic=ogl&q=a-mi-kuk")
    page.wait_for_selector("#list .card", timeout=15000)
    card = page.locator("#list .card").first
    check("Tome of Beasts 2" in card.inner_text(), f"an OGL card names its book ({card.inner_text()[:80]!r})")
    card.locator(".card-open").click()
    page.wait_for_selector("#detail[open]", timeout=5000)
    body = page.locator("#dBody").inner_text()
    check("Fear of Fire" in body and "Open Game License" in body and page.locator("#dBody .dsb-abil, #dBody .dsb-section").count() > 0, "an OGL creature opens a full stat block with its OGL credit")
    page.locator("#dBody [data-add]").click()
    page.wait_for_timeout(200)
    page.locator("#closeDlg").click()
    load(page, base + "?ed=2014")   # OGL unticked: the saved encounter still resolves the OGL creature
    page.wait_for_timeout(1500)
    check("A-mi-kuk" in page.locator("#encounter").inner_text(), "a saved encounter with an OGL creature still shows it with OGL unticked")
    page.evaluate("localStorage.removeItem('dnd.encounter')")
    page.locator("#licCtl [data-lic-credits]").click()
    page.wait_for_selector("dialog.lic-dlg[open]", timeout=3000)
    dlg = page.locator("dialog.lic-dlg").inner_text()
    check("Tome of Beasts 2. Copyright 2020 Open Design LLC" in dlg and "Creative Commons" in dlg, "Credits lists each book's Section 15 / CC BY line")
    page.locator("dialog.lic-dlg summary").click()
    check("OPEN GAME LICENSE" in page.locator("dialog.lic-dlg pre").inner_text().upper() and "15. COPYRIGHT NOTICE" in page.locator("dialog.lic-dlg pre").inner_text(), "Credits carries the full OGL 1.0a with Section 15")
    check(page.locator("#licCtl input[data-lic=private]").count() == 0, "no Private full text box without a loaded pack")
    # a private pack (a tiny test file here): the box appears, and a facts card shows the pack text, marked private
    import json, tempfile, os
    fake = os.path.join(tempfile.mkdtemp(), "test-pack.json")
    with open(fake, "w", encoding="utf-8") as f:
        json.dump({"v": 1, "kind": "dnd-private-pack", "built": "test", "texts": {"monster": {"baphomet|OotA": "TEST PACK TEXT for Baphomet."}}}, f)
    page.locator("dialog.lic-dlg input[data-lic-file]").set_input_files(fake)
    page.wait_for_function("document.querySelector('#licCtl input[data-lic=private]')", timeout=5000)
    page.locator("dialog.lic-dlg [data-lic-close]").click()
    check(not page.locator("#licCtl input[data-lic=private]").is_checked(), "a loaded pack adds the Private full text box, unticked")
    load(page, base + "?ed=2014&lic=std.facts.private&bk=OotA&q=baphomet")
    page.wait_for_selector("#list .card", timeout=5000)
    page.locator("#list .card .card-open").first.click()
    page.wait_for_selector("#detail[open]", timeout=5000)
    check("TEST PACK TEXT" in page.locator("#dBody .lic-text-private").inner_text(), "with Private ticked, a facts card shows the pack text, marked private")
    page.locator("#closeDlg").click()
    page.evaluate("indexedDB.deleteDatabase('dnd-pack'); Object.keys(localStorage).filter(k => k.startsWith('dnd.lic.')).forEach(k => localStorage.removeItem(k))")
    # Book filter (always there now): grouped by sources.js, filters the list
    load(page, base + "?ed=2014&lic=std.facts&bk=VGM")
    books = set(page.locator("#list .card .tag.book").all_inner_texts())
    check(books and all(b.startswith("Volo's Guide to Monsters") for b in books), f"?bk=VGM shows only Volo's creatures ({list(books)[:2]})")
    load(page, base + "?ed=2014&ob=1")
    check(page.locator("#licCtl input[data-lic=facts]").is_checked(), "an old ?ob=1 link still turns on the other-book creatures")
