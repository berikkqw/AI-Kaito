"""Explicit local commands, also available without an API key."""
import re
from .i18n import tr


def local_reply(message, tool_call, language):
    request = message.strip()
    normalized = request.casefold().rstrip('.!?')
    if normalized in {'/help', 'көмек', 'помощь'}:
        return tr('offline_help', language)
    if normalized in {'/plan', 'show my plan', 'show my tasks', 'покажи мой план', 'покажи задачи', 'бүгінгі жоспарымды көрсет', 'жоспарымды көрсет', 'қандай жұмысым қалды'}:
        tasks = tool_call('list_tasks', {})
        if not isinstance(tasks, list):
            return str(tasks)
        remaining = [task for task in tasks if task['status'] != 'done']
        return '\n'.join(f"• {task['title']} · {tr(task['priority'], language)} · {task['duration']} {tr('minutes', language)}" for task in remaining) or tr('nothing_here', language)
    match = re.fullmatch(r'(?:/task|тапсырма қос|добавь задачу|add task)\s+(.+)', request, re.I | re.S)
    if match:
        result = tool_call('create_task', {'title': match[1]})
        return tr('task_saved', language, title=result['title']) if isinstance(result, dict) and 'title' in result else str(result)
    match = re.fullmatch(r'/open\s+([\w .-]{1,100})', request, re.I)
    if match:
        return str(tool_call('open_application', {'app_name': match[1]}))
    return None
