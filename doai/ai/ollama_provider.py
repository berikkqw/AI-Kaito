"""Compatibility for retired saved Ollama tasks; no model/runtime is loaded."""
from ..i18n import tr
class OllamaProvider:
    def __init__(self,config,*args,**kwargs):
        self.config=config;self.history=[];self.tools={};self.tool_names=set();self.last_error_type='ollama_removed'
    def clear(self):self.history.clear()
    def preload(self,cancelled):
        from .local_runtime import LocalError
        raise LocalError('ollama_removed')
    def capabilities(self,*args,**kwargs):return set()
    def check(self,vision=False):return tr('ollama_removed',self.config.language)
    def reply(self,message,attachments,tool_call,cancelled):
        if cancelled.is_set():raise InterruptedError()
        self.last_error_type='ollama_removed'
        return self.check()
