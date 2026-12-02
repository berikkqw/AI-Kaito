"""Per-controller tools: never mutate the global legacy tool registry."""
from ..tools.registry import TOOLS,Tool,schema,S
from ..permissions import Tier
from .. import platform_win
from urllib.parse import urlencode


def island_tools(timer,config,commands=None):
    # File/window/input operations retain CRITICAL, fresh-per-action approval.
    tools=dict(TOOLS)
    def media(action):
        return platform_win.media_control(action)
    from .study import read_document
    extras=[
        Tool('read_document',schema({'path':S('Absolute PDF, DOCX or UTF-8 text path')},['path']),Tier.CRITICAL,'Read one document and send its contents to the selected agent after explicit approval.',read_document),
        Tool('web_search',schema({'query':S('Search phrase to open in the default browser')},['query']),Tier.CONFIRM,'Open web search results in the browser; does not read the results',lambda query:platform_win.open_website('https://www.google.com/search?'+urlencode({'q':query}))),
        Tool('set_timer',schema({'mode':S('stopwatch, countdown or pomodoro'),'seconds':S('1 to 86400 seconds')},['mode','seconds']),Tier.SAFE,'Start an internal timer',lambda mode,seconds:timer.start(mode,int(seconds))),
        Tool('media_control',schema({'action':S('play, pause, toggle, next, previous')},['action']),Tier.CONFIRM,'Control current Windows media session',media),
        Tool('set_volume',schema({'value':S('0..100 master volume')},['value']),Tier.CONFIRM,'Set system volume',lambda value:platform_win.volume_control(float(value))),
        Tool('read_clipboard',schema({},[]),Tier.CONFIRM,'Read current text clipboard after explicit approval',platform_win.read_clipboard_text),
    ]
    tools.update({t.name:t for t in extras})
    if commands is not None:
        from .voice_commands import Command
        tools['play_music']=Tool('play_music',schema({'query':S('Optional local track name; empty request plays the current track, a favorite, or radio')},[]),Tier.CONFIRM,'Play native music or search for a named song. Never claim a search played audio.',lambda query='',cancelled=None:commands.execute(Command('track',query) if query else Command('music','play'),cancelled))
    return tools
