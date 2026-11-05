"""Latency-path checks use fake providers/capture, never real microphone or actions."""
from threading import Event
from unittest.mock import Mock,patch

from test_voice_commands import bridge
from doai.ai.prompts import system_prompt
from doai.config import Config


def test_wake_capture_does_not_wait_for_provider_probe(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args)
    with patch('doai.local_voice.available',return_value=True),patch('doai.services.voice.wait_for_phrase',return_value=None) as capture,patch('doai.services.agent_router.choose_voice_agent') as probe:
        b.start_wake()
        assert len(jobs)==2
        # Even a pending credential store/network probe leaves capture runnable.
        assert jobs[0][0]() is None
        capture.assert_called_once();probe.assert_not_called()
        jobs[1][1]('ollama')
    b.wake_cancel.set()


def test_probe_cache_avoids_reopening_credentials_on_each_listener(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args)
    b.voice_agent_chosen=Mock()
    b.prepare_voice_agent(b.wake_cancel)
    assert len(jobs)==1
    jobs[0][1]('ollama')
    b.prepare_voice_agent(b.wake_cancel)
    assert len(jobs)==1
    b.config.local_model='another-installed-model'
    b.prepare_voice_agent(b.wake_cancel)
    assert len(jobs)==2


def test_delayed_probe_cannot_change_agent_during_command(bridge):
    b=bridge;b.rebuild_provider=Mock();b.config.active_agent='anthropic'
    b.busy=True
    b.voice_agent_chosen((b.wake_cancel,'ollama'))
    assert b.config.active_agent=='anthropic'
    b.rebuild_provider.assert_not_called()


def test_wake_resume_respects_disable_pause_and_shutdown(bridge):
    b=bridge;b.start_wake=Mock();b.config.wake_word_enabled=True
    b.resume_wake();b.start_wake.assert_called_once();b.start_wake.reset_mock()
    b.wake_paused=True;b.resume_wake();b.wake_paused=False
    b.config.wake_word_enabled=False;b.resume_wake();b.config.wake_word_enabled=True
    b.config.voice_enabled=False;b.resume_wake();b.config.voice_enabled=True
    b._closing=True;b.resume_wake();b._closing=False
    b.start_wake.assert_not_called()


def test_voice_prompt_is_concise_without_removing_action_safety():
    config=Config(share_personal_context=False)
    spoken=system_prompt(config,voice=True)
    assert 'one to three short sentences' in spoken
    assert 'unless the user asks for a detailed explanation' in spoken
    assert 'fresh approval' in spoken and 'never pretend an action succeeded' in spoken
    assert 'live voice conversation' not in system_prompt(config)


def test_warmup_is_background_and_throttled(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args)
    b.integration=True;b.config.voice_enabled=True;b.config.wake_word_enabled=True
    try:
        b.warm_voice_model('ollama');b.warm_voice_model('ollama')
        assert len(jobs)==1
        with patch('doai.ai.ollama_provider.OllamaProvider.preload',return_value=None) as warm:
            jobs[0][1](jobs[0][0]())
        warm.assert_called_once_with(b.voice_warm_cancel)
        b.warm_voice_model('ollama');assert len(jobs)==1
        b.wake_paused=True;b.voice_warm_model=''
        b.warm_voice_model('ollama');assert len(jobs)==1
    finally:b.integration=False


def test_continuous_wake_listener_refreshes_expired_warmup(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args)
    b.integration=True;b.config.voice_enabled=True;b.config.wake_word_enabled=True
    b.config.active_agent='ollama';b.wake_active=True
    b.voice_warm_model=b.config.local_model
    try:
        with patch('doai.island.time.monotonic',return_value=1000):
            b.voice_warm_at=521;b.maintain_voice_readiness();assert not jobs
            b.voice_warm_at=520;b.maintain_voice_readiness();assert len(jobs)==1
        jobs[0][1](True)
        b.voice_warm_at=0;b.busy=True;b.maintain_voice_readiness()
        assert len(jobs)==1
    finally:b.integration=False;b.wake_active=False
