"""What the player on the overview page shows: the steps of every guide for the app, played on its real screens.

The steps and taps are the ones from the app's own Help (App/Views/TutorialGuides.swift in its repository). player.js plays them.
A step is its text and one or more screens. at("picture", how, tap) is a screen: site/albumvault-pro/guides/img/picture.jpg,
520 x 1130 pixels, how it comes in, and where the finger taps, in pixels.
  how   cut, fade, push (from the right), sheet and cover (from below), drop (a sheet goes away), menu, alert, open and home (an app opens or closes)
  tap   left out: the place in TAPS with the picture's name. A name from TAPS, four numbers, or None for no finger.
  draw  the dots of a pattern, 0 to 24, on the grid "a" (new pattern) or "b" (lock screen).  hold  touch and hold.  look  a ring around something
  rect  where a menu, alert or sheet is on the picture.  top  where a sheet begins.  under  the picture behind it, if it isn't the one before
  read, ms, after  milliseconds: before the finger comes, without a finger, at the end.  still  the picture for people who want less motion
Every step stays long enough to read it.
"""
import html, re

PLUS, MORE = (368, 79, 424, 135), (438, 79, 494, 135)  # the buttons at the top right of a vault
PHRASE = (12, 1041, 212, 1089)                         # "Use recovery phrase" on the lock screen
LONG = [0, 1, 2, 7, 12, 11, 10, 15, 20, 21, 22]        # a pattern with a few turns
EASY = [6, 7, 8, 13, 18]                               # the decoy's: short and simple


def scenes(taps):
    """slug -> [(text, screens)]"""
    def spot(name):
        x0, y0, x1, y1, *kind = taps[name]
        return [x0, y0, x1, y1] + ([round(.27 * (x1 - x0))] if kind == ["icon"] else [30] if kind else [])

    def at(img, how="fade", tap=True, **more):
        out = {"img": img, "in": how}
        if tap:
            out["tap"] = spot(img if tap is True else tap) if isinstance(tap, (bool, str)) else list(tap)
        return out | {k: list(v) if isinstance(v, tuple) else v for k, v in more.items()}

    return {
        "set-up-albumvault": [
            ("Open AlbumVault. Tap <strong>Continue</strong> until you see <strong>Create my vault</strong>, and tap it.", [at("welcome")]),
            ("Draw a pattern of at least 4 dots. Then draw it again.", [at("draw-pattern", "cover", None, draw=LONG)]),
            ("Write the 9 words on paper, then tap <strong>I've written them down</strong>.", [at("setup-3-recovery-phrase-blur")]),
            ("Type the two words it asks for.", [at("setup-4-check-phrase")]),
            ("Your vault is ready. Tap <strong>Continue</strong> and draw your pattern once more to open it.", [at("setup-5-vault-ready")]),
            ("Tap <strong>Protect your first photos</strong> to move photos in.", [at("setup-6-empty-vault")]),
        ],
        "move-photos-into-vault": [
            ("Tap <strong>+</strong>, then <strong>Photos &amp; Videos</strong>.",
             [at("setup-6-empty-vault", "cut", PLUS, read=1700), at("import-1-add-menu", "menu", rect=(188, 72, 508, 356), read=350)]),
            ("Pick your photos, then tap the <strong>checkmark</strong> (or <strong>Add</strong>).",
             [at("import-2-pick-photos", "sheet", top=92, under="setup-6-empty-vault", read=1100)]),
            ("They're encrypted. Tap <strong>Delete Originals from Photos</strong>.",
             [at("import-3-done", "sheet", "05-import", under="setup-6-empty-vault", read=1000)]),
            ("The first time, tap <strong>Allow Full Access</strong>. Confirm, then empty <strong>Recently Deleted</strong> in the Photos app.",
             [at("import-4-photos-access", "alert", rect=(52, 134, 469, 1031), read=1000)]),
        ],
        "back-up-vault-icloud-recovery-phrase": [
            ("In an open vault, tap <strong>⋯</strong>, <strong>Settings</strong>, then <strong>Backup &amp; Recovery</strong>.",
             [at("setup-6-empty-vault", "cut", MORE, read=1700), at("rename-1-more-menu", "menu", rect=(188, 72, 508, 514), read=350),
              at("rename-2-settings", "sheet", (26, 426, 494, 491), under="setup-6-empty-vault")]),
            ("Check that <strong>Encrypted backup to iCloud</strong> is on.", [at("06-backup", "push", None, look=spot("06-backup"), ms=2900)]),
            ("Tap <strong>Check Recovery Phrase</strong> and type your 9 words. It tells you if they still work.",
             [at("06-backup", "cut", (26, 739, 494, 803), read=150), at("backup-2-check-phrase", "sheet", top=92, read=500)]),
            ("Forgot your pattern? On the lock screen, tap <strong>Use recovery phrase</strong>, type the 9 words and draw a new pattern.",
             [at("lock-screen", tap=PHRASE)]),
            ("New iPhone? Sign in to the same iCloud. Tap <strong>I already have a vault</strong>, type the 9 words and draw a new pattern.",
             [at("welcome", tap="have")]),
        ],
        "create-multiple-vaults-decoy": [
            ("In an open vault, tap the <strong>lock</strong>.", [at("01-vault", "cut", "lock")]),
            ("Draw a pattern you haven't used, then tap <strong>Create a new vault with this pattern</strong>.",
             [at("lock-screen", tap=None, grid="b", draw=EASY, read=500), at("setup-1-new-pattern", "cut", read=700)]),
            ("Confirm the pattern. Then write down this vault's own 9 words.",
             [at("setup-2-draw-again", "cover", None, draw=EASY, read=450), at("setup-3-recovery-phrase-blur", read=500)]),
            ("Fill it with harmless photos: plants, recipes, the dog. Keep <strong>Face ID off</strong> for your private vault.", [at("03-decoy", tap=None, look=PLUS, ms=2900)]),
            ("If someone makes you open the app, draw the decoy's pattern. Your other vaults stay closed.",
             [at("lock-screen", tap=None, grid="b", draw=EASY, read=700), at("03-decoy", tap=None, ms=2000)]),
        ],
        "change-app-icon-and-name": [
            ("In an open vault, tap <strong>⋯</strong>, <strong>Settings</strong>, then <strong>App icon</strong>.",
             [at("setup-6-empty-vault", "cut", MORE, read=1700), at("rename-1-more-menu", "menu", rect=(188, 72, 508, 514), read=350),
              at("icon-1-settings-app-icon", "sheet", under="setup-6-empty-vault")]),
            ("Pick an icon, then tap <strong>OK</strong>. Notes is free. The others come with the Pro upgrade.",
             [at("08-disguise", "push", read=1000), at("08-disguise-alert", "alert", (74, 622, 446, 684), rect=(52, 461, 468, 707), read=350)]),
            ("The first time, tap <strong>Continue</strong> and choose <strong>Shortcuts</strong>. (On iOS 17, stop here: only the picture changes.)",
             [at("disguise-continue", "sheet", (26, 957, 494, 1023), top=92, under="08-disguise"),
              at("disguise-share", "sheet", top=649, rect=(10, 648, 510, 1118), read=350)]),
            ("Tap <strong>Add Shortcut</strong>, then <strong>◀ AlbumVault</strong> at the top left.",
             [at("disguise-add", "push", top=0), at("disguise-back", read=450)]),
            ("Go to your Home Screen. Touch and hold the icon still named <strong>AlbumVault</strong>.", [at("disguise-home", "home", None, hold=spot("disguise-done"), read=900)]),
            ("Tap <strong>Remove App</strong>, then <strong>Remove from Home Screen</strong>. Not Delete App: that erases your vaults on this iPhone.",
             [at("disguise-menu", read=500), at("disguise-remove", "alert", rect=(52, 398, 468, 767), read=700)]),
            ("Done. The new icon opens AlbumVault. With Calculator, draw your pattern across its keys.", [at("disguise-done", read=700, still=1), at("lock-screen", "open", None, ms=1700)]),
        ],
        "find-photos-by-text": [
            ("Tap the <strong>search field</strong>.", [at("01-vault", "cut")]),
            ('Type a word you remember from the photo, like "pass".', [at("07-search", tap=None, look=(36, 1032, 398, 1092), ms=2900)]),
            ("Tap a result to open it.", [at("07-search", "cut", read=300, after=500)]),
        ],
        "move-photos-back-to-photos": [
            ("Open the photo and tap the <strong>folder</strong>.",
             [at("rename-4-renamed", "cut", (0, 502, 130, 626, 1), read=1700), at("move-1-open-photo", "cover", read=350)]),
            ("Tap <strong>Move to Photos</strong>.", [at("move-2-move-menu", "menu", rect=(66, 951, 389, 1086))]),
            ("Choose <strong>Save a Copy to Photos</strong>, or <strong>Move to Photos</strong> to take it out of the vault.",
             [at("move-3-choose", "alert", rect=(104, 380, 417, 783), under="move-1-open-photo", read=1100)]),
            ("Done. Anyone who can open your iPhone can now see it in Photos.", [at("move-4-done", "alert", rect=(52, 500, 468, 665), read=900, after=400)]),
        ],
        "rename-vault": [
            ("Tap <strong>⋯</strong>, then <strong>Settings</strong>.",
             [at("setup-6-empty-vault", "cut", MORE, read=1700), at("rename-1-more-menu", "menu", rect=(188, 72, 508, 514), read=350)]),
            ("Tap the vault's <strong>name</strong>.", [at("rename-2-settings", "sheet", under="setup-6-empty-vault")]),
            ("Type a new one, then tap <strong>Done</strong>.", [at("rename-3-type-name", read=1000)]),
            ("The new name is at the top of the vault.", [at("rename-4-renamed", "drop", None, ms=2600)]),
        ],
    }


def reading(text):
    """How long a step stays, at least, in milliseconds: a look at the phone, and 18 characters a second, as subtitles do."""
    return 1200 + 55 * len(html.unescape(re.sub(r"<[^>]+>", "", text)))


def pictures(steps):
    return {s[k] for _, screens in steps for s in screens for k in ("img", "under") if k in s}
