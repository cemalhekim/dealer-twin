"""Generate the standalone English edition of the recorded 04-S viewer."""

from pathlib import Path
import json
import re

root = Path(__file__).resolve().parents[2]
exports = root / "out/exports"
source = (exports / "ASTRA-Blackjack.html").read_text()
start = "<script>window.SCENARIO="
end = ";</script>\n<script>"
page, recording = source.split(start)
scenario, script = recording.split(end)
data = json.loads(scenario)

chapters = [
    (
        "Opening deal",
        "The shuttle advances one card to the pickup pocket and the next into the covered cassette. The cup lifts the card 30 mm and continues rising as the arm moves.",
    ),
    (
        "Cards 15 and 16",
        "While the arm collects card 15, the cassette turns card 16 through 180° inside the cover.",
    ),
    (
        "Player decisions",
        "Action moves from seat 1 to seat 7. A double receives one card. The dealer’s hole card stays face down.",
    ),
    (
        "Dealer reveal",
        "The cup lifts the edge of the 6♦. Contact turns the 10♣ face up. The arm returns the 6♦ to the felt.",
    ),
    ("Dealer draw", "The dealer draws on 16 and stands on 17 or higher."),
    (
        "Settlement",
        "The dealer stands on 19. Each hand is compared with the dealer’s total. A tie returns the stake.",
    ),
    (
        "Lower the scoop",
        "The scoop lowers from 50° to the felt. All three rollers turn inward.",
    ),
    (
        "Collect the centre",
        "The lip slides under the dealer’s cards. Guides centre them as the lower roller feeds each card beneath the stack.",
    ),
    (
        "Move to seat 1",
        "The scoop tilts back 26° to retain the cards, moves to the start of the arc and lowers again.",
    ),
    (
        "Sweep seats 1–7",
        "The scoop follows a 1.89 m arc and a 0.30 m exit at 1.2 m/s. The last pair slides under the spring plate before braking.",
    ),
    (
        "Unload the stack",
        "Above the clear discard box, the pressure plate lifts and the servo opens the base. The cards drop together.",
    ),
    ("Ready for the next hand", "The gate closes and the arm returns to the feeder."),
]
for i, (cap, (title, text)) in enumerate(
    zip(data["captions"], chapters, strict=True), 1
):
    cap.update(title=f"{i} · {title}", text=text)
for result in data["meta"]["marks"]["results"]:
    result["result"] = {
        "Kazandı": "Win",
        "Kaybetti": "Loss",
        "Blackjack": "Blackjack",
        "Berabere": "Push",
    }[result["result"]]
checks = [
    (
        "Shuttle and turn cassette",
        "MuJoCo contact model. Position error for cards 15 and 16 is 0.49 mm and 0.38 mm. Peak height is 31.6 mm.",
    ),
    (
        "Hole card visibility",
        "Rays from the corners of card 16 to four camera distances while inside the cassette.",
    ),
    (
        "Cup travel",
        "43.91 mm relative travel over the round against a 50.8 mm rated stroke.",
    ),
    (
        "Card retention",
        "MuJoCo inverse dynamics. Peak lateral demand is 0.149 N with assumed vacuum and friction.",
    ),
    (
        "On-table reveal",
        "30 mm overlap between cards 8 and 16 in one rigid-card contact scenario.",
    ),
    (
        "19 cards dealt",
        "Two passes, a hit, a double and a dealer draw. Transfers are kinematic.",
    ),
    (
        "Stäubli TS2-80 axis speeds",
        "J1/J2/J3/J4 rated speed usage is 90/88/38/14% during dealing and 90/88/53/22% over the round. Tool acceleration is 83 m/s².",
    ),
    (
        "Deal interval under 650 ms",
        "Command schedule for this replay. Physical cycle time requires controller verification.",
    ),
    (
        "Cleanup under 5 s",
        "Includes unloading. Recorded MuJoCo contacts with the arm positioned at the start of the sweep.",
    ),
]
for check, (name, detail) in zip(data["checks"], checks, strict=True):
    check.update(name=name, detail=detail)

# Replace the complete explanatory paragraphs. Keep the original measured table cells.
page = re.sub(
    r"<p>2–16 .*?</p>",
    "<p>Cards 2–16 use consecutive release intervals. Other times run from command to release. The covered cassette stages the next card. Shuttle travel takes 130 ms, sealing 20 ms and venting 10 ms. Axis speeds stay within 90% of rated limits. The 84 m/s² tip acceleration estimate uses the 0.30 s catalogue cycle.</p>",
    page,
)
page = re.sub(
    r"<p>İlk kart .*?</p>",
    "<p>The first card takes 450 ms with the cassette primed or 680 ms from empty. The table starts at the deal command.</p>",
    page,
)
page = re.sub(
    r'<p class="note">Hazırlama.*?</p>',
    '<p class="note">This replay shows the shuttle configuration. The proposal describes a modular tabletop feeder. Times here apply to the recorded round. Arm travel and card separation are kinematic. Contact sequences use MuJoCo.</p>',
    page,
)
for prefix, value in [
    ("63 ×", "63 × 88 × 0.3 mm, 1.8 g"),
    ("Tek Ø", "One 25 mm suction cup, telescopic shaft and scoop with a servo gate"),
    (
        "Stäubli TS2-80 ·",
        "Stäubli TS2-80 · 380 + 420 mm links, 400 mm vertical travel option, base Y = −100 mm.",
    ),
    (
        "Çift tırnaklı",
        "Twin-pawl shuttle, 160 ms rotating cassette, 38 mm housing and flush pickup pocket.",
    ),
    ("8. kartın", "The arm lifts the exposed edge of card 8 with a 30 mm overlap."),
    (
        "R5 yuvarlak",
        "Rounded R5 guides narrow from a 150 mm mouth to a 94 mm bed. The ramp flattens from 17.7° to 0°. The bed supports 75% of each card.",
    ),
    (
        "Ø22 köpük",
        "22 mm foam roller at 1.65 m/s, sprung roller, 12 mm feed roller and pressure plate with 0.24 N preload, 15 mm stroke and 2 N lift.",
    ),
    (
        "Tek servo",
        "A servo opens the base 87°. Cards drop onto the damped floor of the clear box.",
    ),
    (
        "krupiye kartları",
        "Dealer cards first, then seats 1–7 along a 645 mm radius and a 0.30 m exit. Speed 1.2 m/s, braking 6 m/s².",
    ),
]:
    page = re.sub(
        "<td>" + re.escape(prefix) + "[^<]*</td>", "<td>" + value + "</td>", page
    )

translations = """Mekik besleme|Shuttle feed
Dağıtım|Deal
Temizlik|Cleanup
Hazne|Shoe
416 kart|416 cards
Deney raporu|Simulation report
İşlem sırası|Round sequence
Boşluk · Oynat / durdur|Space · Play / pause
Bir saniye ileri / geri|Step one second
Fare · Döndür / yakınlaştır|Mouse · Orbit / zoom
Otomatik|Auto
Genel|Overview
Üstten|Top
Kesit|Section
Oyuncu görünümünden çık|Exit player view
Oyuncu|Player
Takip|Follow
Etiketler|Labels
Robot kolu|Robot arm
Vakum|Vacuum
Uç mesafesi|Cup travel
Mekik|Shuttle
16. kart|Card 16
Faraş açısı|Scoop angle
Giriş silindiri|Intake roller
Lobi|Lobby
Ağır çekimi aç veya kapat|Toggle slow motion
Ağır çekim|Slow motion
Baştan oynat|Replay
Oynat veya durdur|Play or pause
Tam ekran|Fullscreen
NET POZİSYON|NET POSITION
BAKİYE|BALANCE
TOPLAM BAHİS|TOTAL BET
Raporu kapat|Close report
Süreler ve hedefler|Timing and targets
Ölçüt|Metric
Simülasyon|Simulation
Hedef 10,40 s|Target 10.40 s
Hedef|Target
Kart başına dağıtım (en uzun)|Longest deal interval
Kart başına dağıtım (ortalama)|Mean deal interval
Masa temizliği (19 kart faraşta)|All 19 cards in scoop
Temizlik + boşaltma|Cleanup and unloading
Kart süreleri|Card timing
İlk 16 kart|First 16 cards
kasete ilk yükleme dahil|including initial loading
ilk komut|first command
kapalı|off
· kapalı|· hole card
talep|request
Süre|Time
Kart|Card
Faraş kesiti|Scoop section
bıçak keçede −0,6 mm|Lip depth −0.6 mm
giriş silindiri|Intake roller
bastırma sil.|Guide roller
alt besleme|Feed roller
yaylı baskı plakası|Spring plate
oturak: kartın %75'i|75% support
rampa 17,7° → 0°|Ramp 17.7° → 0°
Kontroller|Checks
Tasarım değerleri|Design parameters
Robot ucu|End effector
Besleme|Feed
Açma|Reveal
Faraş içi|Scoop internals
Faraş|Scoop
Boşaltma|Unload
Oynatma hızı|Playback speed
Zaman|Time
0,1×|0.1×
0,25×|0.25×
0,5×|0.5×
gerçek|real time
Vantuz|Suction cup
Lineer besleme|Linear feed
Çevirme servosu|Flip servo
pasif çene|passive jaw
Yaylı parmak|Spring finger
PTFE bıçak|PTFE lip
Köpük giriş silindiri|Foam intake roller
Bastırma silindiri|Guide roller
Alt besleme silindiri|Lower feed roller
Baskı plakası|Pressure plate
Servo alt kapak|Servo gate
Oturak + arka duvar|Bed and rear wall
Asansör|Lift
Sabit hazne|Fixed shoe
Atık kutusu|Discard box
Kapalı kart|Hole card
Açık kart|Upcard
VAKUM|VACUUM
AÇIK|ON
Dönüyor|Turning
Açık|Face up
Kapalı|Face down
kart tutuyor|holding
boş|empty
Alt kapak|Bottom gate
dev/dk|rpm
geçti|passed
MuJoCo temas kayıtları + kinematik taşıma|MuJoCo contacts + kinematic transfers
kayıt gerçek zamanlı|real-time recording
kare/s|fps
Dur|Stand
Kart iste|Hit
İkiye katla|Double
Yedi oyuncu birer birim yatırır. Bu turda doğal blackjack 3:2 öder.|Seven players bet one unit each. Blackjack pays 3 to 2.
Sen|You
Krupiye|Dealer
Bahisler açık · 1 birim / oyuncu|Bets open · 1 unit per player
Bahisler kapandı|Bets closed
1 birim|1 unit
Kazandı|Win
Kaybetti|Loss
Bobin kovanı|Coil sleeve
Vakum döngüsü|Vacuum loop
pabuç|shoe
Üst|Upper"""
page = page.replace('lang="tr"', 'lang="en"')


def encoded(s):
    return "".join(
        ch
        if ord(ch) < 128
        else (r"\x%02X" % ord(ch) if ord(ch) < 256 else r"\u%04X" % ord(ch))
        for ch in s
    )


for pair in sorted(translations.splitlines(), key=lambda row: -len(row.split("|")[0])):
    old, new = pair.split("|")
    page = page.replace(old, new)
    # Match short words as complete strings to leave library identifiers intact.
    if old in ("Sen", "Dur", "Kart", "Süre", "Zaman", "Takip", "Genel", "Kesit"):
        old, new = '"' + old + '"', '"' + new + '"'
    script = script.replace(encoded(old), new)
script = script.replace('.replace(".",",")', "")
script = script.replace(
    "Mesnet|braketi|taşıyıcı|Köprü|Kapak kolu",
    "Support|bracket|carrier|Bridge|Gate arm",
)
for old, new in {
    "genel": "overview",
    "ust": "topView",
    "kesit": "sectionView",
    "oyuncu": "playerView",
    "arac": "followTool",
}.items():
    page = page.replace(f'data-view="{old}"', f'data-view="{new}"')
    script = re.sub(r"\b" + old + r"\b", new, script)
output = (
    page
    + start
    + json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    + end
    + script
)
target = exports / "ASTRA-04S-EN.html"
if re.search(
    r"[ıİşŞğĞçÇÖöÜü]|\\u01(?:31|30|5F|5E|1F|1E)|\\x(?:F6|FC|E7|DC|D6|C7)", output
):
    raise ValueError("Check untranslated strings before publishing")
target.write_text(output)
print(target)

# Preserve the engineering edition and give the proposal its own player-first entry point.
player = output.replace("<body>", '<body data-camera="player">', 1)
player = player.replace("ASTRA LIVE", "VINGT LIVE").replace(
    "ASTRA</div>", "VINGT</div>"
)
player = player.replace(
    "<title>ASTRA 04-S · Shuttle feed</title>",
    "<title>VINGT · Blackjack player view</title>",
)
player = player.replace(
    "This replay shows the shuttle configuration. The proposal describes a modular tabletop feeder.",
    "This replay uses a shuttle. The VINGT proposal specifies a modular tabletop feeder.",
)
player = player.replace("♛ &nbsp; Lobby", "Engineering view")
# Include labels painted onto the 3D assemblies by the embedded renderer.
player = re.sub(r"ASTRA(?: +/ +0[1-4](?:-[SL])?| 04-S)?", "VINGT", player)
if re.search(r"astra|04-[sl]\b", player, re.I):
    raise ValueError("Legacy branding in the delivery viewer")
target = exports / "VINGT-Player.html"
target.write_text(player)
print(target)
