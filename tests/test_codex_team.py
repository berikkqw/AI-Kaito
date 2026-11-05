from threading import Event
from types import SimpleNamespace
from unittest.mock import patch

from doai.services.codex_agents import PROFILES
from doai.services.codex_team import CodexTeam


def test_five_distinct_models_collaborate_without_tools():
    calls = []

    def reply(self, message, attachments, dispatch, cancelled):
        calls.append((self.agent_id, message, attachments, dispatch))
        return 'Final answer' if self.agent_id == 'codex_astra' else self.agent_id + ' suggestion'

    team = CodexTeam(SimpleNamespace())
    with patch('doai.services.codex_team.CodexCLI.reply', reply):
        answer = team.reply('Build a dashboard', [], None, Event())

    assert answer == 'Final answer'
    assert {identifier for identifier, *_ in calls} == {row[0] for row in PROFILES}
    assert len({model for _, _, model, _ in PROFILES}) == 5
    assert all(not attachments and dispatch is None for _, _, attachments, dispatch in calls)
    assert team.history[-1]['content'] == answer
