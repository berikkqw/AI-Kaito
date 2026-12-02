import json
from array import array
from unittest.mock import Mock
from doai.services.natural_voice import phoneme_shape,timed_viseme,read_word_timing,acoustic_viseme
from test_voice_commands import bridge

def test_three_languages_have_closed_round_wide_shapes():
 for closed,rounded,wide in [('м','ө','і'),('б','о','и'),('p','o','e')]:
  assert phoneme_shape(closed)[0]==0
  assert phoneme_shape(rounded)[1]==1
  assert phoneme_shape(wide)[2]==1

def test_playback_timeline_uses_position_and_silence():
 rows=[(100.,300.,'мом')]
 assert timed_viseme(rows,110,.5)[0]==0
 assert timed_viseme(rows,220,.5)[1]==1
 assert timed_viseme(rows,320,.5)[0]==0
 assert timed_viseme(rows,220,0)==(0.,0.,0.)
 # A seek back uses audio position, not an advancing animation timer.
 assert timed_viseme(rows,220,.5)==timed_viseme(rows,220,.5)

def test_metadata_is_bounded_and_invalid_metadata_falls_back(tmp_path):
 p=tmp_path/'timing.jsonl'
 p.write_text(json.dumps({'type':'WordBoundary','offset':1000000,'duration':3000000,'text':'мама'}))
 assert read_word_timing(p)==[(100.,300.,'мама')]
 p.write_text('invalid');assert read_word_timing(p)==[]
 p.write_text(' '*1000001);assert read_word_timing(p)==[]

def test_acoustic_fallback_handles_silence_and_finite_shapes():
 assert acoustic_viseme(array('h',[0]*200),'Int16')==(0.,0.,0.)
 shape=acoustic_viseme(array('h',[4000,-4000]*200),'Int16')
 assert all(0<=v<=1 for v in shape) and shape[0]>0

def test_personal_touch_escalates_and_pet_cancels(bridge):
 b=bridge;b.config.agent_skins={'ollama':'levi'};b.config.active_agent='ollama'
 b.action('poke');assert b.expression=='surprised'
 b.action('poke');assert b.expression=='offended' and b.poke_count==2
 b.action('pet');assert b.expression=='shy' and b.poke_count==0
 b.clear_expression();assert b.expression==''

def test_focus_keeps_manual_wake_and_only_marks_selected_chat(bridge):
 b=bridge;b.run_job=Mock();b.config.companion_focus=True;b.config.startup_briefing=True
 b.speak=Mock();b.startup_companion();b.speak.assert_not_called()
 b.config.focus_important_chats=['telegram:one']
 b.important_chat_update('telegram',{'other':{'unread':0}},[{'id':'other','unread':1}]);assert not b.focus_alert
 b.important_chat_update('telegram',{},[{'id':'one','unread':2}]);assert not b.focus_alert
 b.important_chat_update('telegram',{'one':{'unread':0}},[{'id':'one','unread':1}]);assert b.focus_alert
 b.mood='sleepy';b.expression='sleepy';b.wake_detected(None)
 assert b.mood=='listening' and b.expression=='' and b.speak.call_count==1

def test_sleep_disabled_wakes_without_starting_sensors(bridge):
 b=bridge;b.run_job=Mock();b.mood='sleepy'
 b.action('companion_sleep',json.dumps({'enabled':False}))
 assert not b.config.companion_sleep and b.mood=='idle'
 assert not b.recording
