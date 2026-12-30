"""Text of the manual. The data tables (purchases, screws, parts, boards) are built by sources.py from the project files.

Blocks: h1 h2 h3 p ul steps (numbered) checks (boxes) note (framed box) tab fig code landscape portrait.
In the text: **bold**, `code`, [text](url), {sec:x} {fig:x} {tab:x} = cross-references.
"""
import sources as F

C = []


def b(kind, *a, **k):
    C.append((kind, a, k))


h1 = lambda id_, t: b("h", 1, id_, t)
h2 = lambda id_, t, **k: b("h", 2, id_, t, **k)
p = lambda *t: [b("p", x) for x in t]
ul = lambda *t: b("list", "ul", t)
steps = lambda *t, **k: b("list", "ol", t, **k)
checks = lambda *t: b("list", "ck", t)
note = lambda title, t, tone="info": b("note", title, t, tone)
tab = lambda id_, cap, head, rows, widths, **k: b("tab", id_, cap, head, rows, widths, **k)
fig = lambda id_, file, cap, mm, alt="", **k: b("fig", id_, file, cap, mm, alt or cap, **k)
landscape = lambda: b("section", "landscape")
portrait = lambda: b("section", "portrait")

# ================================================================ 1
h1("what", "What you are building")
h2("object", "The object")
p("**H-Buddy** is a table speaker for talking to a home assistant and listening to music. It is a round pebble of about **168 × 92 mm**, feet included, with a fabric-covered dome.")
fig("closed", "closed", "H-Buddy finished. Computer drawing: it has not been built yet.", 118)
tab("inside", "What is inside", ["Part", "How many", "What it is for"], [
    ["Main board, 65 × 55 mm", "1", "Runs everything: ESP32-S31 chip, Wi-Fi, two amplifiers, USB-C socket. No battery"],
    ["Control board, Ø 79 mm", "1", "Four microphones in a cross, twelve lights and the button. It sits under the top disc"],
    ["10-wire ribbon cable", "1", "Joins the two boards"],
    ["Dayton Audio DMA45-8 speaker, 8 Ω", "2", "Each in its own sealed chamber, at the front"]], [58, 16, 96])
fig("section", "speaker_section", "H-Buddy cut in half, diagonally. The fabric in red.", 160)

h2("status", "Where the project stands")
note("Status on 30 December 2026", "Case, boards and program are **designed and checked on the computer**. Nothing has been printed, ordered, assembled or tried. "
     "**The forces and temperatures in this manual are estimates**, not measurements.", "danger")
note("The voice has never been tried on a real board", "To talk to H-Buddy you need the [H-Buddy integration](https://github.com/dnviti/ha-h-buddy) for Home Assistant, installed through HACS as a custom repository. "
     "It has been **tried only with a simulated board**. It works with any Assist pipeline, or with [Household Assistant](https://github.com/dnviti/ha-household-assistant), which adds confirmations, permissions and an archive.", "danger")
p("So whoever builds the first H-Buddy is also testing the project. That is why the manual often stops you with a test.")
h2("know", "Five things to know before spending money")
note("1. The bench prototype first", "Four microphones read together with the speakers: the documentation allows it, but nobody has tried it yet. You try it on a breadboard, **before** ordering the boards: {sec:prototype}.", "danger")
note("2. Bottom and base have three weak points", "With rigid parts the main board does not go into the bottom, the USB-C window is narrow for many plugs, and the teeth of the base are printed in thin air. The 3D files **are not corrected yet**. What to do is in {sec:weak}.", "danger")
note("3. After the disc there is no going back", "When the disc has snapped into place, the speaker chambers cover its snap tabs. There is no proven way to take it off without risking breaking it. **Test all the electronics before pressing the disc:** {sec:a_test}.", "danger")
note("4. Heat", "In normal use, in a room at 30 °C, about 52 °C is estimated inside. At maximum without pauses about 63 °C: PETG starts to soften. See {sec:heat}.", "warning")
note("5. The screws are for plastic", "The case uses {n_screws} **thread-forming screws for plastic**. Ordinary screws with a nut will not do: {sec:screws}.", "warning")

h2("stages", "The stages, in order")
tab("stages", "Order of work", ["Stage", "What you do", "When you can move on"], [
    ["1", "Try the circuit on the bench: {sec:prototype}", "The four microphones hear while the speakers play"],
    ["2", "Buy the parts: {sec:bom}", "You have everything"],
    ["3", "Measure the parts and print the test plate: {sec:before}", "All the tests in {tab:reading} are good"],
    ["4", "Order the two boards: {sec:order}", "They have arrived"],
    ["5", "Test the bare boards and flash the program: {sec:bare}", "All the values are right"],
    ["6", "Print the other plates: {sec:printing}", "Parts clean, holes cleared"],
    ["7", "Cut fabric and foam: {sec:cutting}", "You have all the pieces in {tab:foam}"],
    ["8", "Assemble: {sec:assembly}", "The tongue of the bottom has snapped"],
    ["9", "First access and tests with the program: {sec:program}", "The tests in {tab:basic_tests} are right"],
    ["10", "Final checks: {sec:final}", "The whole list is ticked"]], [12, 90, 68], center=(0,))

h2("safety", "Safety")
note("Before touching wires or boards", "**Always** unplug the USB cable before soldering or moving a connection.", "danger")
ul("The tip of the soldering iron is above 220 °C. Put it back on its stand every time you leave it.",
   "Epoxy glue fumes are harmful: open window and gloves.",
   "If you glue ASA with acetone, no flames or sparks: **it catches fire**.",
   "When you file or sand, do not breathe the dust.",
   "Drill bits are turned **by hand**, never with a drill.",
   "For the first hours do not leave H-Buddy on by itself. It is not a certified product: it is for personal use only.")

h2("directions", "How to read this manual")
ul("**Front** is the side of the speakers. **Back** is the side of the USB-C socket.",
   "**Right and left** are those of the **listener**, that is, of someone looking at H-Buddy from the front.",
   "**M1, M2, M3, M4** are the microphones: M1 on the left, M2 on the right, M3 at the front, M4 at the back.",
   "**Crosswise** means: after one screw tighten the one opposite, never the one next to it.",
   "**The boxes** ☐ are checks: tick them with a pen.",
   "**§ 3.1** means: go to section 3.1. In the PDF and in the Word file one click is enough.",
   "The names of the printed parts are those of the files: `dome`, `base`, `bottom`.")
tab("files", "Where the files are, in the `h-buddy` folder", ["Folder", "What is in it"], [
    ["`case/`", "Design of the case, files to print, fabric pattern, pictures"], ["`pcb/`", "The two boards and the files to order them"], ["`prototype/`", "The bench prototype, without a case"],
    ["`firmware/`", "The program"], ["`docs/`", "This manual and the rules between H-Buddy and Home Assistant"]], [40, 130])
p("The licences of the project are in `LICENSE.md`, in the main folder: hardware **CERN-OHL-S-2.0**, program **GPL-3.0-or-later** with an exception for the Espressif libraries, documents **CC BY-SA 4.0**.")
h2("exploded", "All the parts")
fig("exploded_top", "exploded_top", "The parts, from top to bottom: the upper half.", 128)
fig("exploded_bottom", "exploded_bottom", "The parts, from top to bottom: the lower half.", 140)
# ================================================================ 2
DOES, PLAN, HW, NO = ("**Does it**", "D9EFDF"), ("**Planned, to be tried**", "FFF0CC"), ("**Only with different hardware**", "DEE6F5"), ("**Will not do it**", "F8DAD7")
LATER = ("**Planned for later**", "E9E3F4")
h1("can", "What H-Buddy can and cannot do")
note("Today no item is \"Does it\"", "An item moves to \"Does it\" **only after it has been tried** on an assembled H-Buddy. Today it is not assembled and the program has never been tried on this board. "
     "The numbers in this chapter are targets, calculations or measurements on the computer.", "warning")
tab("states", "What the five states mean", ["State", "Meaning"], [
    [DOES, "Tried: it works"], [PLAN, "It is in the design. It has to be tried with the real components: it may work less well than expected"],
    [LATER, "It is not in the program today. An idea for a future version"],
    [HW, "Not possible with these parts. It would need different parts, for example bigger speakers"],
    [NO, "The design does not provide for it"]], [46, 124])
S = [44, 38, 88]
T = ["What", "State", "In plain words"]
h2("can_voice", "Talking and listening")
tab("can_voice", "Voice and microphones", T, [
    ["Answering questions", PLAN, "It sends your question to the assistant and reads the answer out. It uses only the home data that you choose to show it"],
    ["Waking up with a word", PLAN, "\"Okay Nabu\", or \"Hey Jarvis\". The board recognises it. Target: 9 times out of 10 at 3 metres, in silence, and at most one false activation a day"],
    ["Waking up with the button", PLAN, "Press, talk, listen. Useful also when the word is not heard"],
    ["Waking up remotely, with \"Talk\"", PLAN, "A button like the real one, on the web page, in Home Assistant and over MQTT. With the microphones off it **does not listen**"],
    ["Hearing you from a distance", PLAN, "To be tried at 1, 3 and 5 metres, in silence and with the TV on. No distance is guaranteed"],
    ["Being interrupted while it answers", PLAN, "Say the **wake word** again, or press the button"],
    ["Being stopped by just talking", NO, "Without the wake word it goes on answering"],
    ["Hearing you over the music", PLAN, "It knows what comes out of its speakers and removes it from the microphones. The louder it is, the harder it gets"],
    ["Removing the sound of a Bluetooth speaker from the microphones", NO, "That sound arrives late and the delay changes. With the external speaker on it **may not hear you**: use the button"],
    ["Using four microphones together", PLAN, "They help to separate your voice from the others. In Espressif's data, on another chip and with Chinese voices, errors with another person talking drop from 44% with 2 microphones to 6.6% with 4. It will be measured here. If the board cannot manage, the program can use 3 or 2"],
    ["Going on with the conversation", PLAN, "If the answer is a question, it opens the microphones again by itself"],
    ["Recognising who is speaking", LATER, "Not for now: to it you are all the same person, guests and television included. Later, with a voiceprint"]], S)
p("The voice clean-up uses **ESP-SR**, a program by Espressif, the maker of the board. We did not write it, it works only on their chips and the version for this chip is from December 2026.")
h2("can_home", "Controlling the home", new_page=True)
p("**One rule only: it can do what you enable in Home Assistant, and nothing else.** You decide. Keep the internal protections of an installation, for example the safety interlocks of the heating, out of its reach. The house thermostat is controlled like any other object.")
note("It depends on the assistant", "**With Assist, what you expose runs without any confirmation**, and there are no switches, archive or cameras as described here. The confirmations, switches and archive in this chapter are those of Household Assistant.", "warning")
tab("can_home", "Home commands", T, [
    ["Lights and other harmless things", PLAN, "If you enable them they act at once, without confirmation"],
    ["Car charging and thermostats", PLAN, "If you enable them. It asks for confirmation first"],
    ["House door and locks", PLAN, "If you enable them. It **always** asks for confirmation"],
    ["Gate, garage, roller shutters and alarm", PLAN, "If you enable them. Actions with an impact ask for confirmation"],
    ["Scenes and scripts", PLAN, "If you enable them. They count as the riskiest action they contain"],
    ["Cameras", PLAN, "If you expose them and the \"Cameras\" switch is on"],
    ["Home archive", PLAN, "Two switches: one to read, one to edit"],
    ["Private data aloud", PLAN, "If its switch is on. Whoever is in the room hears it"],
    ["Searching the internet", PLAN, "It searches, reads the pages and answers. The words searched leave the house. It is turned off with its switch"],
    ["Spoken confirmation", PLAN, "Answer \"yes, I confirm\", in your language, within 2 minutes. If you stay silent or say something else, the command is cancelled"],
    ["Internal protections of installations", NO, "Do not expose them, or label them `assistant: never` for Household Assistant"],
    ["What you have not enabled", NO, "It does not happen, not even if you ask nicely"]], S)
note("The risk, put simply", "**Anyone within earshot can ask:** a guest, a child, the television, a voice from an open window. "
     "Confirmation avoids mistakes, it **does not recognise people**: a stranger too can say \"yes, I confirm\". If you enable the door, whoever makes themselves heard can have it opened.", "danger")
note("After an internet search it becomes more careful", "A page may contain text written to fool it. So, **in the same message**, it reads neither private data nor cameras: ask for them in a separate question. "
     "It also works the other way round: after reading those, it does not go to the internet. For the rest of that conversation every command asks for confirmation, **except lights and music**.", "warning")
h2("can_permissions", "Deciding what it may do", new_page=True)
p("You do it in Home Assistant, not on H-Buddy. With Assist only the first two lines of the table below apply. The labels, the confirmations and the switches are those of Household Assistant.")
tab("can_permissions", "Where you decide", ["What you want", "What you do in Home Assistant"], [
    ["Allow an object", "Add it under \"Voice assistants\", tab \"Expose\""],
    ["Exclude it", "Remove it from \"Expose\", or for Household Assistant, give it the label **`assistant: never`**"],
    ["Always ask for confirmation", "Label `assistant: ask`"],
    ["Do not ask for confirmation", "Label `assistant: no confirmation`. The house door and locks ask anyway"],
    ["Turn off a whole function", "One switch: {tab:switches}"]], [56, 114])
b("h", 3, "switches", "The six switches")
p("Each H-Buddy has its own, if its assistant supports them. **At the start they are all on**: look at them when you pair it and turn off the ones you do not want. "
  "Later you find them in the \"{ha_name}\" integration, in the menu of the speaker, **\"{ha_permissions}\"**. The change applies at once, even while it is connected: if it is answering it stops and you have to ask again.")
tab("switches", "Switches of each H-Buddy", ["Switch", "What it allows"], [
    ["Commands", "Controlling what you have exposed"],
    ["Cameras", "Saying what they see and what they have detected, turning them on and off"],
    ["Archive: read", "Reading saved recipes, maintenance jobs, objects and due dates"],
    ["Archive: edit", "Saving, correcting and undoing. Reading must be on too"],
    ["Private data aloud", "Who is at home, bills, contacts, documents, number plates and recognised names"],
    ["Internet search", "Searching and reading pages"]], [56, 114])
note("If in doubt, remove", "Leave exposed and switched on only what you would let anyone who walks into the house do. Door, gate, garage and alarm can be kept on the phone only.", "warning")
note("Beware of automations", "If an automation in Home Assistant starts when a light is turned on, it may do other things too. H-Buddy does not see it and cannot stop it.", "warning")
b("h", 3, "who", "Who is speaking")
p("For now it does not recognise people. In Home Assistant it presents itself as **\"H-Buddy\"** with its MAC address, that is, the serial number of its network card, for example `aa:bb:cc:dd:ee:ff`. "
  "You find that name in the action log: you know **which H-Buddy** asked, not **who**. If you lose it or no longer want it, you remove its access from Home Assistant.")
h2("can_network", "Privacy, network and settings", new_page=True)
note("\"It works only from the home network\"", "H-Buddy talks to Home Assistant only when it is connected to the home Wi-Fi. If someone takes it away and connects it to another network, Home Assistant does not let it in. "
     "It also means you cannot use it on holiday or in the office. To control the home from outside there is the phone.")
tab("can_network", "Privacy, network and settings", T, [
    ["Turning off the microphones", PLAN, "From the page, from Home Assistant or by holding the button for 3 seconds. It is **a command of the program, not an electrical disconnection**"],
    ["Keeping all the audio at home", NO, "The wake word stays on the board. The question instead goes to the assistant you chose: with cloud speech engines it leaves the house, with local ones in Assist it does not"],
    ["Working away from home", NO, "Only from the home network"],
    ["Working without internet", NO, "Not tried. It would take an assistant whose transcription, answer and voice all run at home"],
    ["Working without Wi-Fi", NO, "Without a network it does not reach the assistant and receives no music"],
    ["Web page for the settings", PLAN, "It opens from a phone or computer at home, with a password"],
    ["Updating over Wi-Fi", PLAN, "If the new version does not start properly, it goes back to the previous one by itself"]], S)
h2("can_music", "Music and sound", new_page=True)
note("To be confirmed by measurements", "The lines on music and Bluetooth describe the design. They have to be confirmed, or removed, after the tests on the board.", "warning")
tab("can_music", "Music and sound", T, [
    ["Music on its own speakers", PLAN, "It arrives over Wi-Fi and plays at 48 kHz. Home Assistant sees it as a player: play, pause, next, volume"],
    ["\"Put some music on\"", PLAN, "It resumes **what was last played**"],
    ["Searching a song or artist by voice", NO, "It does not search songs. You choose them from Home Assistant"],
    ["Lowering the music when you talk", PLAN, "It drops to 10% in about 0.2 seconds. When the conversation is closed it returns in about 0.8 seconds to the volume you had chosen. Times measured on the computer"],
    ["Music on a Bluetooth speaker", PLAN, "SBC quality at 44.1 kHz. There it stays stereo. Only the music goes: **the voice stays on its own speakers**. It stays in the design only if the tests hold up"],
    ["Receiving music from a phone over Bluetooth", NO, "The design only sends music, it does not receive it"],
    ["Stereo from its own speakers", NO, "The two speakers play **the same thing**: that way the program can remove their sound from the microphones. A few centimetres apart, stereo would hardly be heard anyway"],
    ["Party volume", HW, "At most about 76 dB per speaker at one metre (calculation). Enough to listen in the kitchen"],
    ["Deep bass", HW, "Below about 200 Hz it drops quickly: that is the limit of a 45 mm speaker. For bass use a big Bluetooth speaker"]], S)

# ================================================================ 3
h1("bom", "Bill of materials")
p("Prices with VAT read on {read_on} from the linked pages. The names of the parts are links: in the PDF and in the Word file they open with a click. **The asterisk * means: price to be checked.** The shops are mostly Italian.")
h2("spending", "How much one H-Buddy costs")
tab("spending", "Everything except the boards, shop by shop", ["Shop", "What", "Price", "Shipping"], F.spending(), [38, 62, 28, 42], right=(2, 3), total_row=True)
p("Shipping weighs more than a third. Glue, sandpaper and foam can also be found in a hardware shop.")
tab("budget", "The cost of the first H-Buddy", ["Item", "About"], F.budget(), [130, 40], right=(1,), total_row=True)
ul("**The boards are ordered in batches.** Five assembled pairs cost about ${five}, that is €{five_eur}: €{per_head} for each H-Buddy. Assembling two of them costs ${two}, that is €{two_eur}.",
   "If you make five, **each one** costs about **€{total_avg}** (on average, with the shipping that was read). **The first one, though, costs about €{first}**: the boards are ordered in batches anyway.",
   "**Not included:** shipping, VAT and customs on the boards, the shipping marked \"not read\", and the parts without a price in {tab:no_price}.",
   "The filament is counted by consumption. Four new one-kilo spools cost about €{spools}.",
   "**The prototype is extra:** about €175 of parts. The two speakers and the power supply are reused here.")
h2("screws", "Screws")
p("You need screws **for plastic**: a wide, sharp thread that cuts its own seat. Look for \"PT\", \"for thermoplastics\" or \"WN 1452\".")
tab("screws", "Where the screws go", ["Joint", "Size, mm", "How many", "Fitted in"], F.screws(), [66, 34, 26, 44], center=(2,), total_row=True)
tab("screw_shop", "Where to buy them: ScrewsAndMore, Germany", ["Pack", "Needed", "Notes", "Price"], F.screw_purchases(), [62, 20, 66, 22], right=(3,), center=(1,))
ul("The drawing provides for a socket hexagon head, but screws for plastic like that cannot be found. **Torx or cross head is fine.**",
   "Head of the 2.2 screws: **4.2 mm at most**. The seat is 4.4 mm wide. The head size was not written on the shop page: ask for it or measure it.",
   "Real PT screws 2.2 × 10 and 2.2 × 8 are sold by [online-schrauben.de](https://online-schrauben.de/shop/Schrauben/PT-Schrauben-fuer-Thermoplaste/AM-1452-Innenvielzahn-TX-TP-Schrauben-mit-Linsenkopf-und-Innenvielzahn-TX-fuer-Thermoplaste-Kunststoffe-aehnlich-WN-1452/Edelstahl-Rostfrei-A2/2,2-mm-Schraubendurchmesser): 4.0 mm head, about €1 each, €22.78 in all plus €18.90 shipping.",
   "Keep about ten spare of each size. The tests need 2 of 2.2 × 10 and 4 of 3 × 10.")
h2("electronics", "Electronics and cables")
p("The two boards arrive assembled from the factory: {sec:order}. These are the other parts.")
tab("electronics", "Electronics to buy", ["Part", "How many", "Notes", "Shop", "Total"], F.purchases("electronics"), [48, 16, 62, 26, 18], right=(4,), center=(1,))
note("Two measurements that decide", "**Ribbon cable:** with the plug in, **14.5 mm** at most above the board. At 16 it hits the chambers. That is why you buy it without the plastic strain relief on top. "
     "**USB-C plug:** if the base is not corrected, the rubber must be **12.4 × 7.0 mm** at most with rounded corners: {sec:weak}.", "warning")
h2("materials", "Fabric, foam, feet and glue")
tab("materials", "Materials to buy", ["Part", "How many", "Notes", "Shop", "Total"], F.purchases("materials"), [48, 18, 60, 26, 18], right=(4,), center=(1,))
note("The fabric has to be tried", "It must stretch **at least {min_stretch}% in every direction** and be about 0.6 mm thick, from 0.45 to 0.8. The shop page gives neither: order a sample first. Ordinary speaker cloth will not do.", "warning")
tab("no_price", "Also needed, but no price was read", ["Part", "How much", "What it is for"], [
    ["**1.5 mm** closed-cell foam", "4 discs of 8 mm", "Ears of the chambers. **Shop not found**"],
    ["Neutral silicone", "One tube", "Seals the cable hole in the two chambers"],
    ["Polyester wadding", "1.5–2 g per chamber", "Inside the chambers, away from the cone"],
    ["Soft cable grommet, Ø 4.4 mm, 2.4 hole, 2.5 long", "2", "Holds the cable in the chamber hole. Rubber or TPU. **It has to be bought:** there is no file to print"]], [58, 38, 74])
h2("parts", "Printed parts")
tab("parts", "Parts to print", ["Part", "How many", "Face on the plate", "Supports", "Infill", "Plate"], F.parts(), [38, 17, 42, 42, 15, 16], center=(1, 4, 5))
tab("filament", "Filament by colour, test pieces included", ["Colour", "Plates", "Weight"], F.filament(), [90, 40, 40], right=(2,), total_row=True)
p("Grams calculated by the ElegooSlicer printing program, supports included. The colour is free: all that matters is that `light_ring` lets the light through.")
h2("tools", "Tools")
checks("3D printer with a plate of at least 180 × 180 mm and a 0.4 nozzle", "Caliper", "Multimeter", "Better if you have a bench power supply with a current limit: it is for the first test", "Fine-tip soldering iron and solder: speaker cables and button",
       "Screwdriver to suit your screws, with a **shank at least 60 mm long**", "Small flat screwdriver", "Drill bits of **1.8, 1.9 and 2.6 mm**, to be turned by hand", "Fine file and 120 sandpaper", "Sharp scissors and a craft knife",
       "Red and blue washable marker, paper tape", "Gloves, tweezers, a bucket of water and a 4 mm tube for the leak test")
h2("check_first", "To check before paying")
checks("Size of the screw heads: 4.2 mm at most for the 2.2 ones.", "Stretch and thickness of the fabric, on the sample.", "Real price of the foam and where to find the 1.5 mm one.", "Size of the rubber of the USB-C plug of the power supply.",
       "Ribbon cable without a strain relief on top of the plug.", "Price of the button: read only in a search engine summary.", "Real quote for the boards, with shipping, VAT and customs.")
# ================================================================ 4
h1("before", "Before you start")
h2("prototype", "Make the bench prototype first")
p("The prototype is the same circuit made with ready-made modules, on a breadboard. It has no case. It uses the same pins as the real boards, so what you learn holds later too.")
tab("prototype", "What it proves", ["Question", "Why you need to know first"], [
    ["Do the four microphones hear together, while the speakers play?", "Nobody has tried it on this chip yet. If it does not work, the boards have to be changed"],
    ["Does the program remove the sound of the speakers from the microphones?", "Without it, H-Buddy does not hear the voice over the music"],
    ["Can the chip carry four microphones, Wi-Fi and music together?", "If not, three or two microphones are used"],
    ["Does music to a Bluetooth speaker work?", "If the tests do not hold up it is removed from the design"]], [80, 90])
steps("Read `h-buddy/prototype/README.md`: list of parts, about €175 plus shipping.",
      "Follow the guide to print, `h-buddy/prototype/breadboard/h-buddy-breadboard.pdf`. It has five blocks, with a test after each.",
      "If a test does not come out right, stop at that block.")
note("The test that decides", "If the four microphones do not give a clean signal while the speakers play, **do not order the boards**.", "danger")
h2("caliper", "Measure the real parts")
p("Do it with the caliper, when the parts arrive and before printing the case.")
tab("caliper", "Measurements to check", ["☐", "What you measure", "In the design", "Limit"], [
    ["☐", "Fabric, thickness when lightly pressed", "0.6 mm", "from 0.45 to 0.8 mm"], ["☐", "Speaker: thickness of the flange", "3 mm", "the same"], ["☐", "Speaker: depth behind the flange", "26.1 mm", "no more"],
    ["☐", "Rubber of the USB-C plug, width and height", "–", "12.4 × 7.0 mm; with the corrected base 13.6 × 8.0"], ["☐", "Ribbon cable plug, plugged in, above the board", "13 mm", "**14.5 mm at most**"],
    ["☐", "Button: total height from the board", "4.3 mm", "**no more**, or it stays pressed"], ["☐", "Head of the 2.2 screws", "3.8 mm", "4.2 mm at most"], ["☐", "Thickness of the two boards", "1.6 mm", "from 1.44 to 1.76 mm"]], [8, 76, 32, 54], center=(2,))
p("If a measurement is out of limits **stop**: the drawing of the part that uses it must be corrected before printing it.")
h2("weak", "Decide what to do about bottom and base")
p("The checks on the computer found three weak points in the case. The boards are fine as they are. For each point you have two ways.")
tab("weak", "The three weak points", ["Part", "The problem", "Correction of the drawing", "If you print the part as it is"], [
    ["`bottom`", "The two rear pins block the main board under the lips", "Lips 0.3 mm further back. The two rear pins 1.2 mm lower", "File the burrs off the board and slide it in tilted by 45–50 degrees. The lips must give by 0.2–0.3 mm: **they may break**"],
    ["`base`", "The USB-C window, 13.8 × 8.2 mm, is narrow and has very rounded corners", "Window of about 14.6 × 9.0 mm, corners of 1.5", "Use a plug with rubber up to 12.4 × 7.0 mm and corners of 2.5. One of 13.6 × 8.0 goes through only if it has **semicircular short sides**"],
    ["`base`", "The teeth that hold the bottom stick out 6.9 mm into thin air, 2.7 mm above the plate. The one for the tongue 9.1 mm", "Supports on the base: 61 g and 2 h 16 min, instead of 53 g and 1 h 43 min", "Look at the teeth of `test_base`, on plate 1. If they are soft or ragged, **turn the supports on**"]], [18, 48, 48, 56])
note("The recommended way", "Have the drawings of bottom and window corrected **before** printing plates 3 and 5. That day check this manual again too. On 30 December 2026 the files in the `case/` folder are still the ones to be corrected.", "warning")
h2("tests", "Print and do the tests")
p("Plate 1 holds only test pieces, cut out of the real ones: {tests_time} and {tests_g} g. The settings are in {sec:settings}. **Use the same filament as for the real parts.**")
fig("bench", "bench", "The twelve test pieces.", 150)
tab("bench", "Which pieces go together", ["Test", "Pieces", "What you need"], [
    ["Fabric at the bottom", "`test_dome` + `test_lower_ring`", "A scrap of fabric, 2 screws 2.2 × 10"], ["Disc snap", "`test_upper_ring` + `test_disc`", "–"], ["Base snap", "`test_base` + `test_lower_ring`", "–"],
    ["Bottom hook", "`test_bottom` + `test_base`", "–"], ["Microphone", "`test_mic` + `mic_cap_x1`", "A circle of fabric"], ["Glue", "`test_joint_tongue` + `test_joint_groove`", "Glue, sandpaper"],
    ["Foam seal", "`test_seal_a` + `test_seal_b`", "3 mm foam, 4 screws 3 × 10"]], [38, 74, 58])
b("h", 3, "test_fabric", "Fabric and screws")
steps("Wrap the fabric over the rim of `test_dome`.", "Lay `test_lower_ring` on it and drive the 2 screws 2.2 × 10, one turn at a time.", "Stop when the ring touches.", "Pull the fabric hard.")
b("h", 3, "test_snaps", "Snaps")
steps("Slide `test_base` into `test_lower_ring`: the arm goes in and snaps.", "Lay `test_bottom` under `test_base` and turn it: the hook pulls it flush.", "Press `test_disc` into `test_upper_ring`: the snap tab snaps.", "Assemble and take apart each pair **ten times**.")
b("h", 3, "test_micseat", "Microphone seat")
steps("Cover `mic_cap_x1` with a circle of fabric, edge turned under.", "Slide it into `test_mic`: the fabric must stay taut, without creases and flush.")
b("h", 3, "test_water", "Glue and air seal, with water")
steps("Glue `test_joint_tongue` and `test_joint_groove` as you would a chamber: {sec:a_speakers}, from the glue step on.",
      "Wait the time written on the glue pack.",
      "Put the 3 mm foam between `test_seal_a` and `test_seal_b`. Close with 4 screws 3 × 10.",
      "Push the tube into the 4 mm hole of the first piece and seal around it with your fingers or a bit of silicone.",
      "Put the piece under water and blow **gently**.",
      "Watch for ten seconds: no bubbles must come out of the joint.",
      "Repeat with the second piece.")
tab("reading", "How to read the tests", ["What you see", "What it means", "What to do"], [
    ["The fabric slips", "Fabric too thin", "Use two layers, or change fabric"], ["The ring does not reach the stop, or the fabric gets cut", "Fabric too thick", "Change fabric"],
    ["A rib splits while screwing", "Dirty hole or wrong screw", "Clear the hole by hand with the bit. Check the screw"], ["The screw spins freely", "Thread stripped", "Tighten less. Use real PT screws"],
    ["A snap cracks or turns white", "Layers not bonding", "Raise the nozzle temperature, lower the fan, dry the filament"], ["Bubbles from the glued joint", "Too little glue or leaking plastic", "Sand better, continuous bead. Check that the piece is 100% infill"],
    ["The teeth of `test_base` are soft or ragged", "They are printed in thin air", "Turn the supports on for the `base` before plate 3: {sec:recess}"], ["Bubbles from the foam", "Foam crooked or open-cell", "Fit it again or change it"]], [54, 46, 70])
note("Do not go on with a failed test", "The real parts have the same joints and cost many more hours of printing.", "danger")
# ================================================================ 5
h1("order", "Order the two boards")
p("The boards are ordered already assembled. Here is the JLCPCB way, which asks for **two orders**, one per board. PCBWay is simpler, and is in {sec:pcbway}. The files are in `h-buddy/pcb/production/`.")
fig("boards", ["main_3d", "control_3d"], "On the left the main board, on the right the control board seen from below.", 160)
note("Before paying", "The datasheet of the ESP32-S31 module is still preliminary: download it again and check that the pins have not changed. If you can, have **two** assembled, try them, and only then order the others.", "warning")
h2("integrity", "Check the files")
p("In the `h-buddy/pcb` folder give this command. The two numbers must be equal to the ones below. If they differ, the files have changed and must be reviewed before ordering.")
b("code", ["sha256sum production/*/gerber.zip"])
b("code", [x for h, n in F.HASHES for x in (n + ":", h)])
h2("module", "The ESP32-S31 module first")
p("The module is called `ESP32-S31-WROOM-1-N16R16V`. On 30 December 2026 JLCPCB had none, so it has to be procured first:")
steps("On the site open Parts Manager, then Order Parts, then Global Sourcing Parts.", "Search for `ESP32-S31-WROOM-1-N16R16V`.", "Order **one more** than the boards to assemble.", "Wait for it to arrive in stock: 9–15 working days. Only then order the main board.")
h2("order_board", "The bare board")
p("Upload `gerber.zip` and check these fields. Those not mentioned stay as they are.")
tab("order_board", "Order fields", ["Field", "Main", "Control"], F.BOARD_ORDER, [60, 55, 55])
h2("order_assembly", "The assembly")
tab("order_assembly", "Assembly fields", ["Field", "Value"], F.ASSEMBLY, [60, 110])
p("In the \"PCBA Remark\" field copy these sentences. For the **main** board:")
b("code", F.wrap(F.ORDER_NOTES["main"]))
p("For the **control** board:")
b("code", F.wrap(F.ORDER_NOTES["control"]))
h2("preview", "The preview of the parts")
p("Before payment the site shows the parts on the board. Look at them one by one. Keep the main board with the USB at the bottom, the control board with the connector at the top.")
tab("preview", "Where pin 1, or the mark, must be", ["Parts", "Right position"], F.PREVIEW, [60, 110])
steps("If a part is turned, use \"Rotate\" until the pin 1 dot coincides.",
      "**U1, the module, is the most uncertain:** it may appear turned or shifted by about 3.8 mm. Ask for written confirmation, as the sentence to copy says.")
h2("button_part", "The button")
p("The JLCPCB order does not include the button of the control board: you solder it. It is an Omron `B3F-4000`, 12 × 12, **4.3 mm high**.")
steps("Insert the button from the face marked \"BACK\".", "Check that it sits flat.", "Solder the 4 pins on the other face.")
h2("pcbway", "Or from PCBWay")
p("They do everything, module and button included. Use the same values as in {tab:order_board}, then \"Assembly Service\":")
tab("pcbway", "Assembly at PCBWay", ["Field", "Value"], F.PCBWAY, [60, 110])
p("In the notes put the two sentences of {sec:order_assembly} and add:")
b("code", ["SW1 is through-hole on the bottom side"])
note("Do not swap the files", "`cpl_jlcpcb.csv` is only for JLCPCB, `cpl_pcbway.csv` only for PCBWay. The rotations differ.", "warning")
h2("board_cost", "What they cost")
tab("board_cost", "Estimate for 5 pairs from JLCPCB, in dollars", ["Item", "Main", "Control"], F.COSTS, [90, 40, 40], right=(1, 2))
p("In all ${five}, about €{five_eur}. Assembling two of them: ${two}. Outside the estimate: shipping, VAT, customs, rails, X-ray and surcharge for the module. **The quote on the site is what counts.**")
# ================================================================ 6
h1("bare", "Test the bare boards")
p("Do it as soon as they arrive, **before** assembling them. No ribbon cable and no speakers. At the first value outside the table stop.")
h2("rails", "Clean the edges")
p("The main board arrives with two waste strips at the sides, the rails. Where they break off burrs remain.")
steps("If the rails are still there, hold the board near the cut and bend the rail **downwards**, a little at a time. Do not lever on the antenna or on the USB-C.",
      "File the whole edge on the USB side **flush**. Take care with the two stretches where the lips of the bottom go: from 11.9 to 15.8 mm and from 54.4 to 57.8 mm from the antenna corner.",
      "File the two sides too, where the snap tabs click.",
      "Remove the dust with a dry brush. **Never compressed air on the control board:** it breaks the microphones.")
h2("power_off", "Without power")
p("Multimeter in ohms, black probe on the `GND` point.")
tab("power_off", "First test: no short circuit", ["☐", "Point", "Right", "Wrong"], F.POWER_OFF, [8, 44, 72, 46])
p("The thresholds are cautious estimates. Write down the values of the first good board and use them for the others.")
h2("power_on", "With little current")
p("Bench power supply at 5.0 V, limit **0.2 A**, + on `USB` and − on `GND`.")
tab("power_on", "Second test: voltages", ["☐", "Point", "Expected value"], F.POWER_ON, [8, 72, 90])
fig("points", ["main_3d_top", "control_3d_top"], "The test points are the yellow dots, with the name beside them. On the left the main board, on the right the control board.", 168)
h2("flashing", "Flash the program")
p("You need a Linux computer with about 6 GB free. The USB-C cable is enough: no adapters.")
steps("Connect the USB-C of the main board to the computer.",
      "Check that the port appears: `ls /dev/ttyACM0`.",
      "Open the terminal in the `h-buddy` folder and give the commands below, one at a time. `prepare` is needed **only once**.",
      "Wait for it to finish. If an error appears do not go on.")
b("code", ["cd firmware", "./hb prepare                 # downloads the tools, about 6 GB", "./hb build s31_smd           # builds the program", "./hb flash s31_smd bench     # writes it, with the test commands"])
p("If the port does not appear: hold `BOOT`, press and release `RESET`, then release `BOOT`. If the port has another name write it in front, for example `PORT=/dev/ttyACM1 ./hb flash s31_smd bench`.")
note("Written, but never tried on this board", "The program for the real boards is so far **only compiled**. No board has run it yet.", "danger")
h2("board_tests", "One part at a time")
p("Raise the limit of the power supply to 1 A, or use the USB. **Cut the power before every connection.**")
steps("Connect the control board with the ribbon cable. It goes in one way only.",
      "**Still without power**, multimeter in ohms: between `A` on the main board and `A` on the control board about 47 Ω. The same between `B` and `B`.",
      "Apply power. On the `3V3` point of the control board you find between 3.2 and 3.4 V.",
      "Open a terminal on the port of the board, at 115200. Type one command per line, as in {tab:bench_commands}.",
      "Cut the power. Connect the speakers to `SPK L` and `SPK R`, plus to plus. Power up again and try the tones at low volume.",
      "Let it play for an hour at medium volume. U4, L1 and the module must stay cool enough to touch with a finger.",
      "Unplug everything.")
tab("bench_commands", "Test commands", ["☐", "Type", "What must happen"], [
    ["☐", "`board`", "It answers with the name of the board, 16 MB of flash memory and 16 of PSRAM"], ["☐", "`light red`, then `green` and `blue`", "All twelve lights change colour"], ["☐", "`button`", "For 15 seconds it writes \"pressed\" and \"released\" when you use the button"],
    ["☐", "`levels 10`, while talking", "The values of M1, M2, M3 and M4 all four go up"], ["☐", "`tone left`, then `tone right`", "The right speaker plays, with a clean note"], ["☐", "`echo`", "Four delays of a few thousandths, similar to each other. No \"not heard\""]], [8, 62, 100])
note("Do it now, not later", "A faulty board is easy to change now. Inside the case it is not.", "warning")
# ================================================================ 7
h1("printing", "3D printing")
p("All the parts are in **a single file**: `case/print/h-buddy_plates.3mf`, {n_plates} plates ready for the Elegoo Centauri Carbon 2. For a Bambu printer there are five plates in `case/print/bambu/`. For the others, the single parts in `case/print/stl/`.")
note("Before printing plates 3 and 5", "They hold `base` and `bottom`, the two parts with the weak points. Decide first what to do: {sec:weak}.", "warning")
h2("material", "PETG or ASA")
tab("material", "The two materials", ["", "PETG", "ASA"], F.MATERIALS, [40, 65, 65])
ul("**For the first H-Buddy use PETG.** It is easier and enough for normal use.",
   "**ASA** is for when it stays in a hot room, in the sun, or plays loud for hours. It wants an enclosed printer and shrinks by about 0.5%: compensate for it in the printing program.",
   "`light_ring` is in natural PETG in any case.", "The values are typical. The label of your filament comes first.")
h2("settings", "Settings")
tab("settings", "Settings already saved in the file, for PETG", ["Item", "Value"], F.SETTINGS, [70, 100])
p("**Infill matters.** Chambers and ducts are at 100%, otherwise air passes between the walls and the bass disappears.")
h2("plates", "The plates")
tab("plates", "Plates, times and grams calculated by ElegooSlicer", ["Plate", "Name", "Parts", "Filament", "Time", "Grams"], F.plates(), [14, 32, 57, 26, 24, 17], center=(0,), right=(4, 5), total_row=True)
steps("Open `h-buddy_plates.3mf` with ElegooSlicer.",
      "Check the four filaments: 1 grey like the fabric, 2 dark, 3 white, 4 clear.",
      "**Do not turn the parts.** They already face the right way.",
      "Do not add supports, except those of the base if needed: {sec:recess}.",
      "You already printed plate 1 with the tests: {sec:tests}. Print the others, one at a time.")
fig("plates", "plates_preview", "The parts on the plates. In orange the brim. The small red squares are areas where nothing is printed.", 170)
h2("supports", "Where supports are needed")
ul("**Ducts:** only outside, from the plate, 6 mm high.", "**Front shells of the chambers:** only outside, from the plate, under the wing, 19 mm high.", "**All the other parts:** none.", "**4 mm brim** only on dome and mic caps. Remove it with the craft knife.")
h2("recess", "The base: teeth and USB-C recess")
p("Two parts of the `base` are printed in thin air: the **teeth** that hold the bottom, which stick out 6.9 and 9.1 mm, and the **ceiling of the recess**, a bridge of about 37 mm. For the teeth the printing program warns \"floating cantilever\".")
steps("Look at the teeth of `test_base`, which is already on plate 1. They must be full and straight.", "If they are soft or ragged **turn the supports on for the base** before printing plate 3: 61 g and 2 h 16 min.", "Keep the fan at 60% on the bridges.", "If the ceiling of the base sags, paint supports **only inside the recess**. They are removed from the back.")
h2("cleaning", "Clean the parts")
steps("Remove the brim from dome and mic caps.", "Remove the supports from the two ducts and the two front shells.",
      "Run a drill bit **by hand** through the screw holes: **1.9 mm** in the holes for the 2.2 × 10 screws, **1.8 mm** in those for 2 × 6 and 2.2 × 8, **2.6 mm** in those for 3 × 10. It must only clear them.",
      "Do not go deeper: the speaker holes are **blind**, and a pierced chamber leaks air.",
      "Remove the plastic strings from the 50 holes of each grille.", "Sand with 120 the joint of the four chamber shells.", "Blow the dust away. The boards must be far off.")
checks("The button slides freely inside the light ring.", "The four mic caps go into the seats of the disc.", "The white face of the disc is clean.", "The two halves of each chamber close without forcing.")
# ================================================================ 8
h1("cutting", "Cut the fabric and the foam")
p("The drawings are at 1:1 scale on the pages that follow, and also in `case/fabric/pattern_A4.pdf`.")
note("Never tried on real fabric", "The sizes are calculated for a fabric stretched by about {stretch_pull}%. **Cut a test copy first** and fit it on the dome with the `upper_ring` only.", "warning")
steps("Print the two pages of drawings **at 100%**, without \"fit to page\".",
      "Measure the control line on each sheet: it must be **100 mm** long.",
      "Fold the fabric in two and put the fold on the dash-dot line of {fig:tpl_fabric}.",
      "Turn the sheet until the arrow follows the direction in which the fabric stretches most.",
      "Cut the outer circle, **{d_fabric} mm**, and the central hole, **{d_hole} mm**.",
      "Make the 16 snips of {snip} mm around the hole.",
      "Mark the red line and the blue line with the washable markers, and the eight notches on the edge.",
      "Cut the **4 circles of {d_mic} mm** for the microphones. The centre stays in sight: keep it clean.",
      "Cut all the pieces of {tab:foam} from the adhesive foam.")
tab("foam", "Pieces of closed-cell foam", ["☐", "Shape", "How many", "Thick", "Where it goes"], F.foams(), [8, 66, 17, 19, 60], center=(2, 3))
p("The foam in front of the speakers seals the air: a gap can be heard in the bass. The frames must be whole, without breaks.")
landscape()
fig("tpl_fabric", "tpl_fabric", "Dome fabric, half pattern at 1:1 scale.", F.IMG.width_mm("tpl_fabric"))
b("break")
fig("tpl_small", "tpl_small", "Microphone fabric and foam, 1:1 scale.", F.IMG.width_mm("tpl_small"))
portrait()
# ================================================================ 9
h1("assembly", "Assembly")
note("Colours in the figures", "Grey: already fitted. **Orange: the part of the step.** Red: screws. Blue arrows: the movement. In many figures the case is **upside down**, as when you work on it: look at the word FRONT.")
ul("**A screw in plastic is tightened only a little.** Stop as soon as the part touches: if you insist the thread strips.", "When you put a screw back, first turn it **backwards** until you feel it drop into its thread. Then screw in.",
   "This order has been checked on the computer: every part goes through and every screw can be reached. **Change it and something no longer goes in.**")
h2("a_disc", "The control disc")
fig("a_disc", "m_01", "The disc, face down. The numbers are the order of assembly.", 136)
steps("Lay the disc face down on a cloth, with the front away from you. You recognise the front in {fig:orientation}.",
      "Insert `light_ring`.", "Insert the `button`. It must move freely.",
      "Cover a `mic_cap` with a circle of fabric, centred and taut. Turn the edge under and trim it at about {trim} mm.",
      "Insert the mic cap from behind into one of the four seats. Repeat with the other three.",
      "Put a holed foam disc at the bottom of each mic cap, **hole on hole**.")
fig("orientation", "board_orientation", "Disc seen from below. The red circle marks the **two** small ribs close together: the peg goes in there. In the other three corners there is only one.", 150)
steps("Lay the control board in, with the button towards the disc. **The direction matters:** the connector goes on the side opposite the two small ribs, towards you, as in {fig:orientation}. The word \"FRONT\" is on the side of the two ribs.",
      "Check again: the four holes are equal, so **the board screws down even if it is turned wrong**.",
      "Put in the **4 screws 2 × 6**. Tighten them crosswise, one turn at a time, without forcing: they press the microphones onto the foam.",
      "Press the button twenty times: it must click and come back every time.", resume=True)
note("The tiny microphone holes are delicate", "No glue, needles, compressed air or vacuum cleaner: the microphone breaks.", "warning")

h2("a_speakers", "The speakers in the chambers", new_page=True)
p("Each chamber is made of two shells. Do these steps for the left one and then for the right one.")
fig("a_speakers", "m_02", "The parts of a chamber, in the order of assembly.", 165)
steps("Slide the grommet onto the JST cable. Then pass the two bare wires through the hole of the **rear shell**, from outside to inside. The connector stays outside: it does not go through the hole.",
      "Solder the wires to the speaker: that of pin 1 to `+`, that of pin 2 to `−`. **Look at the numbers, not the colours.** About 15 cm of cable must remain outside.",
      "Stick the square 2 mm foam around the hole of the front shell.",
      "Insert the speaker into the shell.",
      "Drive **4 screws 3 × 10**, crosswise, without forcing. The holes are blind.",
      "Put 1.5–2 g of wadding in the rear shell, **away from the cone** of the speaker.",
      "Try closing the two shells **without glue**. They must match.",
      "Open window and gloves. Mix the epoxy and fill the groove of the front shell with a **continuous** bead: {fig:joint}. With ASA, ASA dissolved in acetone is fine too.",
      "Close the shells and hold them pressed with tape until the glue is hard. The time is on the pack.",
      "Push the grommet into the hole and fill around the cable with silicone. Let it dry.",
      "Write \"L\" or \"R\" on the cable.")
fig("joint", "joint", "The joint between the two shells, cut and seen from above: the tongue goes into the groove full of glue.", 80)
h2("a_leak", "Leak test of the chambers")
note("A leaking chamber ruins the bass", "Now it can be repaired. Later it cannot. Wait for glue and silicone to be dry.", "warning")
steps("Press the cone of the speaker **gently and straight**, with two fingers on the edge of the cone.", "Let go: it must come back **slowly**.", "If it springs back there is a leak. Brush soapy water along the joint and around the cable, without wetting the speaker, and look for bubbles while you press.",
      "Dry, seal the leak with glue or silicone and repeat.", "When it is right, stick the 3 mm foam frame on the edge of the speaker.")
checks("The left chamber holds.", "The right chamber holds.", "You have used 4 screws 2 × 6 and 8 screws 3 × 10: 12 in all.")

h2("a_upper", "The fabric at the top", new_page=True)
fig("a_fabric", "m_03", "Upper ring, fabric and screws.", 138)
steps("Put `upper_ring` inside the dome, **from below**. Fit it now: later it no longer goes through. The peg is at the front, on the listener's **right**. Do not screw it yet.",
      "Lay the fabric over the dome, with the **blue line on the crest**.",
      "Take the edge of the hole into the mouth and underneath, between dome and ring. Hold it with bits of tape.",
      "Turn the dome over. Put in the **8 screws 2.2 × 10**, only resting. You need the long screwdriver.",
      "Tighten them crosswise, one turn at a time. Stop when the ring touches.",
      "Remove the tape.")
fig("upper_lock", "upper_lock", "The mouth in section: the fabric, in red, is held tight between dome and upper ring.", 112)
h2("a_ducts", "The two ducts")
p("They carry the sound from the speaker to the grille. They go in before the lower ring, otherwise they do not fit.")
fig("a_ducts", "m_04", "Ducts, dome upside down.", 138)
steps("Stick the 3 mm foam on the **curved edge** of each duct. No gaps must remain.", "Keep the fabric lifted, open around the dome.", "Peel off the paper and press the first duct against the dome, **centred on the holes** of the grille.", "Do the same with the second.", "Look from outside: all the holes must end inside the duct.")
h2("a_lower", "The fabric at the bottom", new_page=True)
fig("a_lower", "m_05", "Lower ring, dome upside down.", 138)
steps("Pull the fabric by the eight notches, in opposite pairs. The **red line** must reach the rim.",
      "Lay `lower_ring` on it. The two **wide notches go at the front**, around the ducts.",
      "Press: the two spring hooks snap under the grilles and hold the fabric there.",
      "Put in the **8 screws 2.2 × 10**, crosswise, one turn at a time.",
      "If the fabric creases, loosen, pull and tighten again.",
      "Tighten until the ring touches. Cut off the surplus fabric.")
fig("lower_lock", "dome_lock", "The rim in section: as it rises, the lower ring pulls the fabric and clamps it.", 112)
checks("The fabric is taut and without creases.", "The two grilles are covered.", "When pulled, the fabric does not slip.", "You have used another 16 screws: 28 in all.")

h2("a_chambers", "The two chambers", new_page=True)
fig("a_chambers", "m_06_under", "The chambers go up from below, held a little towards the centre.", 104)
steps("Put a 1.5 mm foam washer on the two front ears of each chamber.",
      "Raise the left chamber keeping it **3 mm towards the centre**.",
      "Once at the top, push it **forwards** against the duct. The foam is squeezed, and only then do the holes line up.",
      "Hold it pressed. From the mouth, at the top, put in **one screw 2.2 × 8**: {fig:a_mouth}.",
      "Do the same with the right chamber.",
      "From below, put in the **4 screws 2.2 × 10**, two per chamber.",
      "In the dark, put a light behind the grille: no light must pass between foam and speaker.")
fig("a_mouth", "m_06_mouth", "First the two screws at the top, from the mouth. With the disc fitted they can no longer be reached.", 92)
checks("The speaker cables come out at the back, free.", "You have used another 6 screws: **{n_screws} in all**. No more are needed.")

h2("a_test", "Test everything before closing the disc", new_page=True)
note("This is the last chance", "From the next section on, disc, chambers and fabric **cannot be opened again without risking breaking the snap tabs**. Do not skip this test.", "danger")
steps("Turn the finished disc over on a cloth, next to the dome.",
      "Lay the main board on a dry piece of cardboard. No metal under or near it.",
      "Plug the ribbon cable into the disc and into the main board.",
      "Plug in the speakers: \"L\" to `SPK L`, \"R\" to `SPK R`.",
      "Connect the USB-C and do all the tests of {tab:bench_commands} again, at low volume.",
      "Raise the volume a little and listen: no buzzing, no puffing from the grilles.",
      "Now flash the normal program: `./hb flash s31_smd`.",
      "Unplug the USB. Unplug the speakers and the ribbon cable **from the main board only**.")
checks("All four microphones hear.", "Both speakers play, on the right side.", "The twelve lights come on.", "The button answers every time.")

h2("a_close_disc", "Close the disc")
fig("a_close_disc", "m_07", "The disc goes down with the ribbon cable already plugged in.", 138)
steps("Check {sec:a_test} again. Have you ticked everything?",
      "Lower the ribbon cable into the well **behind** the chambers.",
      "Lay the disc on. The peg of the upper ring goes in between the two small ribs: there is **one way only**. If it stays raised, turn it, do not force it.",
      "Press on the edge, all round, until the six snap tabs click.", "The disc must be flush all round.")
h2("a_base", "The base", new_page=True)
fig("a_base", "m_08", "Base, case upside down.", 138)
steps("Turn the case over on a cloth.", "Lay the base on it: the **USB recess goes at the back**, opposite the speakers.", "The five arms go into the windows of the ring. Press above each one until it snaps.")
h2("a_board", "The main board in the bottom", new_page=True)
fig("a_board", "m_09", "Board and bottom. The USB-C faces backwards.", 138)
note("There is a known fault here", "With the corrected `bottom` the board goes in tilted by about 15 degrees, without forcing. With the **uncorrected** one it has to be tilted by 45–50 degrees, and the two lips must give a little: {sec:weak}.", "warning")
steps("Check that the edges of the board are filed **flush**.",
      "**Never push the board straight down:** the lips would have to give by 0.8 mm and they break.",
      "Hold the board tilted, with the USB-C down: about 15 degrees with the corrected bottom, 45–50 with the other.",
      "Slide the USB-C edge **under the two lips**.",
      "Lower the front side gently. The four plastic pins go into the four holes.",
      "Press at the front until the two snap tabs click.",
      "**If it does not go in, do not force it.** Take it out and file the two rear pins down, by up to 1.2 mm. It is half of the correction and has not been tried: if it is not enough the corrected bottom has to be printed again.",
      "Stick the two foam discs on the two tall rests of the bottom (they are part of it, not print supports).")
note("Never a metal screw", "Only the plastic pin goes into the hole next to the antenna. Metal within 15 mm weakens the Wi-Fi.", "warning")
h2("a_bottom", "Close the bottom", new_page=True)
fig("a_bottom", "m_10", "Bottom, case upside down.", 128)
steps("Hold the open bottom next to the case.", "Plug the ribbon cable into `CONTROL CABLE`. The plug must not exceed 14.5 mm.", "Plug in the speakers: \"L\" to `SPK L`, \"R\" to `SPK R`.", "Keep the cables **away from the antenna**, on the opposite side of the board.",
      "Connect the USB-C for a moment: the light comes on. Unplug.",
      "Lay the bottom on turned by about **6 degrees** anticlockwise. No cable must stay trapped.",
      "Press it flush and turn it **clockwise**, seen from below, until the tongue **snaps**. At the start it may rub a little near the USB recess.",
      "Clean the four seats and stick the feet on.",
      "Insert the USB-C plug into the recess: it must go in **all the way** without forcing.")
checks("The bottom is flush and no longer turns.", "Shaking gently, nothing rattles.", "The USB-C plug went all the way in.", "On the table it does not rock.")
# ================================================================ 10
h1("program", "Program and first access")
note("What to expect", "Page, commands and lights are those written in the program. **No real board has tried them yet:** go step by step. What is missing is in {sec:untried}.", "danger")
p("You have already flashed the program: {sec:flashing} and {sec:a_test}. It is ours, in C++, and has a web page for the settings.")
h2("access", "First access")
note("Do it at once", "Until you finish the setup the H-Buddy network is open: anyone nearby can get in.", "warning")
steps("Connect the power supply. The light breathes blue: it is ready to be set up.",
      "On the phone connect to the Wi-Fi network **`H-Buddy-XXXX`**. It has no password.",
      "If the page does not open by itself, type `http://192.168.4.1` in the browser.",
      "Step 1 of 3: choose the home Wi-Fi and type its password. It must be a **2.4 GHz** network.",
      "Step 2 of 3: give it a name, for example Kitchen.",
      "Step 3 of 3: choose the password of the page, at least 8 characters, **different** from the Wi-Fi one. Press \"Connect\".",
      "Put the phone back on the home Wi-Fi. Open the address shown, of the kind `http://h-buddy-xxxx.local`.")
fig("page", ["w_setup", "w_home"], "The web page: first setup and home page. The data are examples.", 96)
h2("pairing", "Connecting the assistant")
p("Install the [H-Buddy integration](https://github.com/dnviti/ha-h-buddy) with HACS, as a custom repository, restart Home Assistant and add it under Settings, Devices & services. It has been **tried only with a simulated board**. Its README also explains the address Home Assistant needs.")
steps("On the page open \"Home assistant\", type the address of Home Assistant, for example `https://home.example.org`, and press \"Save\".",
      "Get the six-digit code. It is valid for **5 minutes**.",
      "In Home Assistant open Settings, Devices & services, \"{ha_name}\", press \"{ha_pair}\" and type the code.",
      "Choose the name and the assistant. With Assist choose the pipeline; an assistant with permissions shows its **switches, all on**: {sec:can_permissions}.",
      "Go back to the page: it must say \"Connected and ready\".")
h2("basic_tests", "Basic tests")
p("They are done from the web page. \"What it hears\" shows a bar for each microphone: **Left** is M1, **Right** is M2, **Front** is M3, **Rear** is M4 (at the back).")
tab("basic_tests", "Basic tests", ["☐", "Test", "Right result"], [
    ["☐", "Open \"Status and restart\"", "\"Everything is fine.\" and the uptime rises without starting over"],
    ["☐", "Watch \"What it hears\" and gently scratch the fabric near M1", "\"Left\" moves, more than the others"],
    ["☐", "The same near M2, M3 and M4", "The right bar moves each time"],
    ["☐", "Low volume, then \"Sound and microphones\" and \"Play test sound\"", "The sound is clean"],
    ["☐", "Raise the volume a little at a time", "No buzzing, no distortion, no restart"],
    ["☐", "Press the button", "The light turns steady blue: it is listening"],
    ["☐", "Press \"Talk\" on the web page", "The same, with the start sound"],
    ["☐", "Say \"Okay Nabu\"", "The same, without the button"],
    ["☐", "While it answers say \"Okay Nabu\" again", "It stops and listens to the new question"],
    ["☐", "Hold the button until the light turns red, after 3 seconds, and release it", "A different sound, dim red light, bars at zero. \"Talk\" does not listen and says so"],
    ["☐", "Unplug and plug the power back", "The microphones are still off"],
    ["☐", "Hold the button for 3 seconds again", "It listens again"]], [8, 80, 82])
h2("use", "Wake word, button and light")
ul("**Wake word:** \"Okay Nabu\". On the page you can choose \"Hey Jarvis\".",
   "**To interrupt an answer:** say the wake word again, or press the button. **Just talking does not stop it.**")
tab("press", "The button", ["Held for", "When you release it"], [
    ["Less than 3 seconds", "Talk or stop, as chosen on the page"], ["From 3 to 6 seconds", "Turns the microphones off or on again. The light turns red or green when it is time to release"],
    ["From 6 to 10 seconds", "Nothing. The light flashes red as a warning"], ["**10 seconds**", "**Erases all the settings**, without waiting for you to release it"]], [50, 120])
tab("light", "What the light says", ["Light", "Meaning"], [
    ["Breathing blue", "To be set up"], ["Slow orange", "No network, or assistant not connected"], ["Off", "Idle"], ["Steady blue", "Listening"], ["Purple", "Thinking"], ["Green", "Speaking"],
    ["Steady dim red", "Microphones off"], ["Flashing red", "You asked it to listen, but the microphones are off"], ["Bright red", "Error"], ["Fast white", "Updating"]], [60, 110])
h2("mute", "Turning off the microphones")
tab("mute", "Three ways, the same effect", ["From where", "What you do"], [
    ["H-Buddy", "Hold the button for **3 seconds**. You hear a different sound"],
    ["Web page", "The \"Mute microphones\" button on the home page"],
    ["Home Assistant", "The \"Microphones\" switch: on means it listens"]], [60, 110])
p("They stay off after a restart too. The assistant can turn them off if you ask it, but **it cannot turn them back on by voice**: with the microphones off nobody can have asked it.")
note("It is a command of the program, not an electrical disconnection", "The program stops the microphones and throws the audio away. But the microphones stay connected: you are trusting the program. **To be sure it does not listen, unplug the USB-C cable.** It is also the only way to turn H-Buddy off.", "warning")
h2("talk", "The \"Talk\" virtual button")
p("It does **the same thing** as a short press of the real button. When idle it starts listening and lowers the music. While listening it cancels. While thinking or speaking it stops it.")
tab("talk", "Where to find it", ["From where", "What you press"], [
    ["H-Buddy web page", "The big button on the home page"],
    ["Home Assistant", "The \"Talk\" button on the \"H-Buddy\" device. It can also be used in an automation"],
    ["MQTT, if you turned it on", "The button that appears by itself in Home Assistant"]], [60, 110])
ul("**Mute always wins.** With the microphones off the virtual button does not listen, and tells you so.",
   "**It can be seen and heard.** When it starts remotely the ring lights up and there is a start sound. They cannot be turned off: whoever is in the room must know.",
   "**It erases nothing.** The reset with a 10 second press works only on the real button.",
   "The assistant cannot press \"Talk\" by itself.")
h2("updating", "Updating without opening the case")
steps("On the computer, in the `firmware` folder, give `./hb build s31_smd`.",
      "On the web page open \"Update\" and choose the file `firmware/build/s31_smd-full/h-buddy-s31_smd.bin`.",
      "Do not cut the power while the light is white.",
      "Wait for it to restart. If something is wrong within 5 minutes, it goes back to the previous version by itself.")
h2("untried", "What is still to be tried")
p("Nothing on this list has ever been tried on a board with the ESP32-S31:")
checks("Flashing over the cable and the first access.", "Reading the four microphones together with the speakers.", "The alignment between what comes out of the speakers and what the microphones hear: it is needed to remove the echo.",
       "ESP-SR, Espressif's program that cleans the voice.", "Whether the processor can carry four microphones together with Wi-Fi, music and Bluetooth. If not, in \"Sound and microphones\", item \"Microphones used\", you choose 3 or 2.", "Music over Wi-Fi and Bluetooth output.", "The link with Home Assistant, the home commands, the six switches and the internet search.")
p("The times with which the music goes down and comes back are measured **on the computer**, not on the board. The list of what it can and cannot do is in {sec:can}.")
h2("risks", "Things to know about security")
ul("The web page uses http: the password travels in clear text on the home network. Do not open the page to the internet.",
   "Whoever has the password of the page can upload another program.",
   "The Wi-Fi and MQTT passwords are saved in clear text in the board. Before giving H-Buddy away hold the button for 10 seconds to erase everything.",
   "**MQTT, if you turn it on, travels in clear text:** its password and the commands cross the network unencrypted. Whoever can write on the MQTT server can turn muted microphones back on and start listening.",
   "If the home Wi-Fi is missing for 5 minutes, H-Buddy opens a fallback network **without a password**. There the password of the page travels in clear text: **do not log into the page if there are strangers nearby**.",
   "The lockout after wrong passwords remembers only **8 addresses**: someone on the home network who uses more can get around it.")
# ================================================================ 11
h1("final", "Final checks, problems and maintenance")
h2("checklist", "Final list")
p("**The case**")
checks("The fabric is taut, without creases and without visible glue.", "The disc is flush and the button clicks.", "You have used {n_screws} screws.", "The bottom no longer turns and the feet are stuck on.", "The USB-C plug goes all the way in and does not press on the case.")
p("**Sound and voice**")
checks("Both speakers play and you hear the same thing from them.", "Nothing buzzes, not even at high volume.", "The bars of all four microphones move.", "With the microphones off the ring is red and the bars stay at zero.",
       "It stops when you say \"Okay Nabu\" again and when you press the button.", "The Wi-Fi stays connected in the room where it will be.", "At full volume, for one minute, it does not restart.", "**After two hours of music the plastic is not soft and the USB recess does not burn your finger.**")
h2("problems", "Common problems")
tab("problems", "What to check", ["What happens", "Likely cause", "What to do"], [
    ["It does not turn on", "Plug not all the way in, or weak power supply", "Use a plug with smaller rubber: {sec:weak}. 5 V 3 A power supply"],
    ["The computer does not see the board", "Charge-only cable, or program stuck", "Change cable. With the case open use `BOOT` and `RESET`: {sec:flashing}"],
    ["It restarts when the sound is loud", "The power supply cannot keep up", "Try another 3 A power supply"],
    ["Lights, button and microphones are all dead", "Ribbon cable unplugged", "Open the bottom and press the plug on `CONTROL CABLE`"],
    ["One speaker is silent", "Cable unplugged", "Open the bottom and press the plug on `SPK L` or `SPK R`"],
    ["All the microphones are silent, the lights are not", "Microphones turned off by the program", "If the ring is red hold the button for 3 seconds"],
    ["M1 and M2, or M3 and M4, are silent together", "A data wire broken: `A` for the first pair, `B` for the second", "Change the ribbon cable. Measure as in {sec:board_tests}"],
    ["One microphone hears little", "Fabric or foam in front of the hole", "Use fewer microphones in the program. To repair it the disc has to be opened: see {sec:reopen}"],
    ["The Wi-Fi is weak", "Cables close to the antenna", "Open the bottom and move them at least 15 mm away"],
    ["Little bass, or puffing", "A chamber or a duct leaks air", "It can only be repaired by opening the chambers. {sec:a_leak} has the test not to skip"],
    ["It buzzes on certain notes", "Loose screw, or vibrating cable", "Open the bottom and check the 4 screws under the chambers. See whether a cable touches a chamber"],
    ["The bottom turns back by itself", "The tongue has not snapped, or has broken", "Turn it until it snaps. If it is broken print `bottom` again"]], [50, 50, 70])
h2("heat", "How hot it can get")
note("These are estimates, with a possible error of 30%", "Nobody has yet measured the temperature inside a real H-Buddy.", "warning")
tab("heat", "Temperature inside, in a room at 30 °C", ["Use", "Inside", "What it means"], [
    ["Normal", "about 52 °C", "PETG holds, but with less margin"], ["Light and volume at maximum, without pauses", "about 63 °C", "PETG starts to soften: ASA is needed"]], [62, 30, 78])
ul("Keep it away from sun, radiators and cookers.", "Do not cover it and leave the slots underneath and at the back free.", "The design asks to limit the light to 50%. The program of the real boards already stops it at **{led_max}%** of the maximum: do not raise it.",
   "For loud and long music print in ASA, or send the music to a Bluetooth speaker.", "If the base warps, or the bottom is loose, switch off and print again in ASA.")
h2("reopen", "Opening the case again")
p("**Open it as little as possible.** Threads in plastic and snaps last only a few times.")
tab("reopen", "What can be opened again", ["Part", "Can it?", "How"], [
    ["`bottom`", ("Yes", "D9EFDF"), "Snap tongue. This opens up main board and connectors"], ["Main board", ("Yes, a few times", "FFF0CC"), "Two snap tabs and two lips"], ["`base`", ("Yes, a few times", "FFF0CC"), "Five arms, from inside"],
    ["Disc, microphones, button", ("Not in a proven way", "F8DAD7"), "The six snap tabs are covered by the chambers"], ["Chambers and speakers", ("No", "F8DAD7"), "The two screws at the top are covered by the disc. The shells are glued"], ["Fabric", ("No", "F8DAD7"), "Disc and chambers would have to come off"]], [46, 36, 88])
b("h", 3, "open_bottom", "Opening the bottom")
steps("Unplug the USB and turn H-Buddy over on a cloth.", "Find the **tongue slot**: {fig:hook}, on the right.", "With the flat screwdriver **pull the tongue down**, that is, towards you.", "Holding it down, turn the bottom **anticlockwise** by about 6 degrees.", "Lift the bottom **gently**: the cables are still attached.", "Unplug the ribbon cable and the two speakers, pulling on the plugs and never on the wires.")
fig("hook", "hook_and_tongue", "On the left a hook of the bottom under its tooth. On the right the snap tongue and the slot for the screwdriver.", 165)
b("h", 3, "open_board", "Removing the main board")
steps("With a fingernail open the two front snap tabs, one at a time.", "Lift the front side of the board.", "Slide it out of the two lips. Do not pull on the antenna.")
b("h", 3, "open_base", "Removing the base")
steps("Remove the bottom first.", "From inside, push one arm **outwards** until it unhooks.", "Keep that side lifted and go on to the next arm.")
h2("fabric_clean", "Cleaning the fabric")
p("The fabric does not come off to be washed. Clean it in place.")
steps("Unplug the USB.", "Brush it with a soft, dry brush.", "For a stain use a **barely damp** cloth, without wetting the grilles.", "Let it dry completely before switching on again.", "**Never a vacuum cleaner or compressed air on the disc:** the microphones break.")
h2("limits", "Known limits")
ul("**Use.** What it can and cannot do is in {sec:can}.",
   "**Volume.** At one metre the maximum is about 76 dB per speaker (calculation). Fine for listening in the kitchen, not for a party.",
   "**Bass.** Below about 200 Hz it drops quickly: that is the limit of a 45 mm speaker.",
   "**Four microphones.** They ask for a lot of computing. If the chip cannot manage, the program uses 3 or 2.",
   "**Consumption.** At most about 0.85 A for the prototype (calculation). The real board limits itself between 1.6 and 1.8 A. The power supply must be 5 V 3 A.",
   "**Voice and privacy.** The question goes to the assistant you chose in Home Assistant: with cloud speech engines it leaves the house. Turning off the microphones is a command of the program: to be certain unplug the cable.")
h2("doubts", "Doubts still open", new_page=True)
p("Only the first H-Buddy built settles them. Note here what you find.")
tab("doubts", "What we do not know", ["☐", "Doubt", "When you find out"], [
    ["☐", "Real temperature inside the case", "After two hours of music"], ["☐", "Seal of the glued chambers", "{sec:test_water} and {sec:a_leak}"], ["☐", "Strength of snaps and hooks: with layers that bond badly some margins drop below 1", "{sec:test_snaps}"],
    ["☐", "How many times the threads in plastic hold", "By putting the same screw back into the test piece"], ["☐", "The teeth of the base and the ceiling of the recess", "By looking at `test_base`, then the `base`"], ["☐", "Force and life of the foam", "After a few months"],
    ["☐", "The sizes of the fabric", "With the test copy: {sec:cutting}"], ["☐", "The board in the bottom: lips, snap tabs, burrs", "{sec:a_board}"], ["☐", "The four microphones and the echo", "{sec:prototype}"], ["☐", "Dropping and repeated use", "Never calculated and never tried"]], [8, 102, 60])
tab("snaps", "Snaps and hooks: estimated margins, in parentheses those of a poor print", ["Test", "Load and travel, PETG", "PETG", "ASA"], F.SNAPS, [58, 52, 30, 30], center=(2, 3))
p("A margin of 1 means that it breaks exactly at that load. The design asks for at least 1.2 for the snaps and 2 for pulling off the bottom. At 55 °C the bottom drops to 1.6 in PETG. **The real strength may be from half to more than double.**")
# ================================================================ 12
h1("mould", "If one day it is made with a mould")
p("The same case is also designed for injection moulding, the way series products are made. Same parts, same joints, same screws and same boards. For a single H-Buddy it is not needed: moulds make sense for many copies.")
note("It is an idea, not a ready design", "No mould has been made. There is no simulation of how the plastic fills the mould or shrinks. **Before ordering a mould a qualified person has to check it.**", "danger")
h2("mould_changes", "What changes")
tab("mould", "The material of each part", ["Part", "Moulding material"], F.MOULD, [85, 85])
ul("**The chambers are not glued:** the two shells are ultrasonically welded, on the same V tongue. Tongue and groove are reviewed by whoever welds.",
   "**The walls** are 2.4–2.5 mm, the ribs 1.3–1.9, the minimum is 0.8.",
   "**The sides are drafted** by 0.5–1 degree, so the part comes out of the mould.",
   "**The sharp inner edges** of disc, base and bottom must be filleted at 0.3–0.5 mm: there the margins are uncertain.")
h2("mould_hard", "The difficult points")
p("An undercut is a projection that holds the part in the mould.")
tab("undercuts", "Remaining undercuts", ["Part", "Area, mm²", "What is left"], F.UNDERCUTS, [66, 28, 76], center=(1,))
p("The point to discuss with the mould maker is the **disc**: its six stretches of snap bead need lifters, or a forced ejection of about 1.5%.")
h2("mould_doubts", "Before talking to a mould maker")
checks("The first 3D printed H-Buddy works, heats little and sounds good.", "The weak points of {sec:weak} are corrected in the drawings.", "Bottom, disc and base have been recalculated in the real material.",
       "Someone has looked at the rules for selling: H-Buddy has no CE certification and no radio tests.")
