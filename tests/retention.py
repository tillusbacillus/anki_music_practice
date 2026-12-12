from unittest.mock import MagicMock
import sys, tempfile
from pathlib import Path
for m in ('aqt','aqt.qt','aqt.utils'):sys.modules[m]=MagicMock()
import src as v
mw=v.mw
col=mw.col
mw.state="review"
card=mw.reviewer.card
card.id=42
card.queue=1
card.note_type.return_value={'name':v.NAME}
note=dict(TempoHistory='',Takes='manual [sound:test.wav]',StartBPM='60',Category='')
card.note.return_value=col.get_note.return_value=note
col.get_card.return_value=card
col.media.write_data.side_effect=lambda n,b:n
v.Capture=MagicMock()
v.Capture.return_value.wav.side_effect=lambda:temp()
def temp():
    with tempfile.NamedTemporaryFile(delete=False) as t:
        p=Path(t.name)
    p.write_bytes(b'fake')
    return p
def run(bpm,ease,expected,change=0):
    html=v.render('',card,'reviewQuestion')
    assert 'VIEW_ID' not in html
    def send(c): v.audio_bridge(None,f'valve-audio:42:{v.view}:{c}',mw.reviewer)
    send(f'record-{bpm}')
    assert v.active
    send('stop')
    if change:v.selected[42]=change
    v.reviewed(mw.reviewer,card,ease)
    assert col.media.write_data.call_count==expected
    assert note['Takes'].count('sound:valve-')==min(1,expected)
    assert 'manual' in note['Takes']
run(100,2,0)
run(65,3,1)
run(75,1,1)
run(65,4,1)
run(60,4,1)
run(125,3,1,120)
run(90,4,2)
assert len(v.session[42])==7
folder=Path(v.folder.name)
v.leave_review()
assert not folder.exists() and not v.session
assert 'best clean · 90' in v.take_panel(card)
data=v.history(note)
f='valve-'+'a'*32+'.wav'
data['takes'].append(dict(file=f,bpm=150,time='2026-01-01T10:00'))
note['Takes']+=f'<div>2026-01-01T10:00 � 150 BPM [sound:{f}]</div>'
v.retain_best(col,note,data,None)
assert f not in note['Takes'] and len(data['takes'])==1
print('Retention, session cleanup, playback buttons and legacy migration passed')

