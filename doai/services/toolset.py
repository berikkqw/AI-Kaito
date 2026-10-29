"""Per-controller tools: never mutate the global legacy tool registry."""
from ..tools.registry import TOOLS,Tool,schema,S
from ..permissions import Tier
from .. import platform_win
from urllib.parse import urlencode


def island_tools(timer,config):
    tools={key:tool for key,tool in TOOLS.items() if tool.tier!=Tier.CRITICAL}
    def media(action):
        if not config.music_enabled:return {'error':'feature_disabled'}
        return platform_win.media_control(action)
    extras=[
        Tool('web_search',schema({'query':S('Search phrase to open in the default browser')},['query']),Tier.CONFIRM,'Open web search results in the browser; does not read the results',lambda query:platform_win.open_website('https://www.google.com/search?'+urlencode({'q':query}))),
        Tool('set_timer',schema({'mode':S('stopwatch, countdown or pomodoro'),'seconds':S('1 to 86400 seconds')},['mode','seconds']),Tier.SAFE,'Start an internal timer',lambda mode,seconds:timer.start(mode,int(seconds))),
        Tool('media_control',schema({'action':S('play, pause, toggle, next, previous')},['action']),Tier.CONFIRM,'Control current Windows media session',media),
        Tool('set_volume',schema({'value':S('0..100 master volume')},['value']),Tier.CONFIRM,'Set system volume',lambda value:platform_win.volume_control(float(value))),
        Tool('read_clipboard',schema({},[]),Tier.CONFIRM,'Read current text clipboard after explicit approval',platform_win.read_clipboard_text),
    ]
    tools.update({t.name:t for t in extras})
    return tools
