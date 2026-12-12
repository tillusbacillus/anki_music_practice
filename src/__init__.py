import json
from pathlib import Path
from aqt import mw, gui_hooks
from aqt.qt import QAction
from aqt.utils import showInfo
from .tempo import evidence, effective_days, number

NAME = "Valve Practice Sheet"
ROOT = Path(__file__).parent
controls = (ROOT / "controls.html").read_text(encoding="utf-8")
selected = {}


def setup():
    col = mw.col
    model = col.models.by_name(NAME)
    if not model:
        model = col.models.new(NAME)
        for field in ("Title", "Sheet", "Category", "StartBPM", "TargetBPM", "Notes", "Takes", "TempoHistory"):
            col.models.add_field(model, col.models.new_field(field))
        tmpl = col.models.new_template("Practice")
        tmpl["qfmt"] = '<main><small>{{Category}}</small><h1>{{Title}}</h1><section>{{Sheet}}</section></main>'
        tmpl["afmt"] = '{{FrontSide}}<hr>{{Notes}}<div>{{Takes}}</div>'
        col.models.add_template(model, tmpl)
        model["css"] = ".card{font:18px system-ui;text-align:center}main{max-width:950px;margin:auto}h1{font:36px Georgia}small{letter-spacing:.08em}img{max-width:100%;height:auto}.valve{border:1px solid #9997;border-radius:12px;padding:14px;margin:18px auto;max-width:700px}.valve input,.valve button{font:inherit;margin:5px}.valve input[type=number]{width:5em}"
        col.models.add(model)
    deck = col.decks.id("Trumpet Practice")
    col.decks.select(deck)
    col.models.set_current(model)
    mw.reset()
    showInfo("Valve Practice Sheet is ready. Click Add, select this note type and a deck, then paste a score image into Sheet. Use Category for comparable exercises. StartBPM and TargetBPM default to 60 and 120. Use Browse to tag, move, edit or delete sheets.")


def practice(card):
    return card and card.note_type()["name"] == NAME


def history(note):
    try:
        data = json.loads(note["TempoHistory"] or "{}")
        return data if isinstance(data, dict) else {}
    except (ValueError, TypeError):
        return {}


def render(html, card, kind):
    if kind not in ("reviewQuestion", "reviewAnswer") or not practice(card):
        return html
    global view
    view = uuid4().hex
    note = card.note()
    data = history(note)
    bpm = selected.get(card.id, data.get("last", number(note["StartBPM"], 60)))
    return html + controls.replace("VIEW_ID", view).replace("TAKE_PANEL", take_panel(card)).replace("CARD_ID", str(card.id)).replace("WORK_BPM", str(number(bpm, 60))).replace("BEST_BPM", str(data.get("best", "—")) if isinstance(data.get("best"), int) else "—")


def bridge(handled, message, context):
    if not message.startswith("valve-tempo:"):
        return handled
    _, cid, tempo = message.split(":")
    card = getattr(context, "card", None)
    if practice(card) and cid == str(card.id):
        selected[card.id] = number(tempo, 60)
    return (True, None)


def reviewed(reviewer, card, ease):
    if not practice(card):
        return
    col = mw.col
    undo = col.undo_status().last_step
    if active and active["cid"] == card.id:
        finish_capture()
    latest = col.get_card(card.id)
    note = latest.note()
    data = history(note)
    bpm = selected.pop(card.id, number(data.get("last"), number(note["StartBPM"], 60)))
    day = str(col.sched.today)
    data["last"] = bpm
    if ease >= 3:
        clean = data.setdefault("clean", {})
        clean[day] = max(clean.get(day, 0), bpm)
        data["best"] = max(data.get("best", 0), bpm)
    take = pending_take.pop(card.id, None)
    if take and take["bpm"] == bpm:
        take["ease"] = ease
    retain_best(col, note, data, take)
    category = note["Category"].strip().casefold()
    if latest.queue == 2 and latest.type == 2 and not latest.odid and category:
        peers = []
        own = evidence(note, data)
        if own is not None:
            for nid in col.find_notes('"note:Valve Practice Sheet"'):
                if nid == note.id:
                    continue
                other = col.get_note(nid)
                if other["Category"].strip().casefold() == category:
                    value = evidence(other, history(other))
                    if value is not None:
                        peers.append(value)
        days = latest.due - col.sched.today
        if days > 1:
            adjusted = effective_days(days, own, peers)
            if adjusted < days:
                latest.due = col.sched.today + adjusted
                col.update_card(latest)
    note["TempoHistory"] = json.dumps(data, separators=(",", ":"))
    col.update_note(note)
    if undo:
        col.merge_undo_entries(undo)


# Recording controls are injected only into the live Valve reviewer.
import re
from datetime import datetime
from html import escape
from uuid import uuid4
from .capture import Capture

active = None
pending_take = {}


from tempfile import TemporaryDirectory
from shutil import move

view = None
session = {}
folder = None
pattern = r"valve-[a-f0-9]{32}\.wav"


def saved(data):
    return [t for t in data.get("takes", []) if isinstance(t, dict)
            and re.fullmatch(pattern, str(t.get("file", "")))]


def best_of(takes):
    return max((t for t in reversed(takes) if t.get("ease") in (3, 4)),
               key=lambda t: t["bpm"], default=None)


def retain_best(col, note, data, take):
    old = saved(data)
    best = best_of(old)
    if take and take.get("ease") in (3, 4) and (not best or take["bpm"] > best["bpm"]):
        try:
            name = col.media.write_data(take["file"], (Path(folder.name) / take["file"]).read_bytes())
        except Exception as exc:
            showInfo(f"Valve could not save the new best recording. The take is still available this session. {exc}")
            return
        best = dict(take, file=name)
    keep = [best] if best else []
    if old == keep:
        return
    # Remove only rows generated by Valve. Preserve manual attachments and undoable media.
    field = note["Takes"]
    for entry in old:
        fn = re.escape(entry["file"])
        field = re.sub(r"<div>\d{4}-\d\d-\d\dT\d\d:\d\d [^<>]*? BPM \[sound:" + fn + r"\]</div>", "", field)
    if best and '[sound:' + best["file"] + ']' not in field:
        field += f'<div>{escape(best["time"][:16])} · {best["bpm"]} BPM [sound:{best["file"]}]</div>'
    note["Takes"] = field
    data["takes"] = keep


def take_panel(card):
    best = best_of(saved(history(mw.col.get_note(card.nid))))
    takes = session.get(card.id, [])
    if active and active["cid"] == card.id:
        return f'<strong>● Recording · {active["bpm"]} BPM</strong> <button data-action="stop">Stop take</button>'
    parts = ['<button data-action="record">Record · 8 beats</button>']
    def play(t, label):
        return f'<button data-action="play-{t["file"]}">{escape(label)}</button>'
    if best:
        parts.append(play(best, f'Play best clean · {best["bpm"]} BPM'))
    if takes:
        parts.append(play(takes[-1], f'Play latest · {takes[-1]["bpm"]} BPM'))
        parts.append(f'<details><summary>This session ({len(takes)})</summary>')
        for i, t in reversed(list(enumerate(takes, 1))):
            grade = {1:"Again", 2:"Hard", 3:"Good", 4:"Easy"}.get(t.get("ease"), "Unrated")
            parts.append(play(t, f'Take {i} · {t["bpm"]} BPM · {grade}'))
        parts.append('</details>')
    parts.append('<div style="font-size:.8em">Good or Easy grades the latest take at this tempo. Only a faster clean take replaces your best.</div>')
    return "".join(parts)


def redraw_audio(card):
    if mw.state == "review" and mw.reviewer.card and mw.reviewer.card.id == card.id:
        mw.reviewer.web.eval(f"window.valveUpdate?.({json.dumps(take_panel(card))})")


def finish_capture():
    global active, folder
    item, active = active, None
    if item is None:
        return
    capture = item["capture"]
    try:
        if mw.col is not item["col"]:
            return
        if folder is None:
            folder = TemporaryDirectory(prefix="valve-session-", ignore_cleanup_errors=True)
        filename = "valve-" + uuid4().hex + ".wav"
        move(str(capture.wav()), str(Path(folder.name) / filename))
        take = {"file": filename, "time": item["time"], "bpm": item["bpm"]}
        session.setdefault(item["cid"], []).append(take)
        pending_take[item["cid"]] = take
    except Exception as exc:
        showInfo(f"Valve could not record the take. {exc}")
    finally:
        capture.close()


def audio_bridge(handled, message, context):
    global active
    if not message.startswith("valve-audio:"):
        return handled
    card = getattr(context, "card", None)
    if context is not mw.reviewer or not practice(card):
        return (True, None)
    _, cid, page, command = message.split(":", 3)
    if cid != str(card.id) or page != view or mw.state != "review":
        return (True, None)
    try:
        if command.startswith("record-") and active is None:
            bpm = number(command[7:], 60)
            selected[card.id] = bpm
            pending_take.pop(card.id, None)
            active = dict(cid=card.id, col=mw.col, bpm=bpm,
                          time=datetime.now().astimezone().isoformat(timespec="seconds"), capture=Capture())
        elif command == "stop" and active and active["cid"] == card.id:
            finish_capture()
        elif command.startswith("play-") and active is None:
            from anki.sound import SoundOrVideoTag
            from aqt.sound import av_player
            name = command[5:]
            if any(t["file"] == name for t in session.get(card.id, [])):
                name = str(Path(folder.name) / name)
            elif not any(t["file"] == name for t in saved(history(mw.col.get_note(card.nid)))):
                return (True, None)
            av_player.play_tags([SoundOrVideoTag(filename=name)])
            return (True, None)
    except Exception as exc:
        showInfo(f"Valve audio error. {exc}")
    redraw_audio(card)
    return (True, None)


def leave_review():
    global folder, view, active
    view = None
    if active:
        item, active = active, None
        item["capture"].close()
    session.clear()
    pending_take.clear()
    selected.clear()
    if folder:
        folder.cleanup()
        folder = None
    mw.reviewer.web.eval("window.valveStop?.()")


def quiet_takes(card, tags):
    if practice(card):
        tags[:] = [t for t in tags if not re.fullmatch(r"valve-[a-f0-9]{32}\.wav", getattr(t, "filename", ""))]


def question_changed(card):
    if active and active["cid"] != card.id:
        finish_capture()
    for cid in list(pending_take):
        if cid != card.id:
            pending_take.pop(cid)

gui_hooks.webview_did_receive_js_message.append(audio_bridge)
gui_hooks.reviewer_did_show_question.append(question_changed)
gui_hooks.reviewer_will_play_answer_sounds.append(quiet_takes)
gui_hooks.reviewer_will_end.append(leave_review)



action = QAction("Set up Valve trumpet practice", mw)
action.triggered.connect(setup)
mw.form.menuTools.addAction(action)
gui_hooks.card_will_show.append(render)
gui_hooks.webview_did_receive_js_message.append(bridge)
gui_hooks.reviewer_did_answer_card.append(reviewed)


