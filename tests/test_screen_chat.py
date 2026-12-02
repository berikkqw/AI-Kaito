from test_camera_conversation import bridge
from doai.services.chat_sessions import ChatSessions

def test_screen_answer_has_own_persistent_chat(bridge):
    old=bridge.chat_store.current
    bridge.messages=[{'role':'user','text':'Previous conversation'}]
    jobs=[]
    bridge.run_job=lambda work,done,*args:jobs.append(done)
    bridge.explain_selection('Explain this question')
    assert bridge.chat_store.current!=old
    assert bridge.tab=='chat' and bridge.level==3
    jobs[-1]('The answer is 42')
    assert bridge.chat_store.flush()
    restored=ChatSessions(bridge.chat_store.path,persistent=True)
    assert restored.selected()['messages'][-1]['text']=='The answer is 42'
    assert any(r['messages'] and r['messages'][0]['text']=='Previous conversation' for r in restored.chats)
