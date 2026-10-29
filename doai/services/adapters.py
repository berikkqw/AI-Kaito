"""Read-only agent adapter contract. Other agents never inherit Claude approvals."""
from typing import Protocol


class AgentAdapter(Protocol):
    name:str
    def normalize(self,payload:dict)->dict:...


class GenericAgentAdapter:
    name='Generic agent'
    def normalize(self,payload):
        if not isinstance(payload,dict) or not isinstance(payload.get('session_id'),str):raise ValueError('invalid_agent_event')
        event=payload.get('event')
        kinds={'start':'SessionStart','action':'PreToolUse','message':'Notification','done':'Stop','error':'StopFailure'}
        if event not in kinds:raise ValueError('invalid_agent_event')
        step=payload.get('step','read')
        # Read-only adapters emit no editable file paths or permission decisions.
        return {'session_id':'generic:'+payload['session_id'][:160],
            'adapter':str(payload.get('agent',self.name))[:80],'cwd':str(payload.get('project',''))[:1000],
            'hook_event_name':kinds[event],'tool_name':{'read':'Read','edit':'ObservedEdit','test':'Bash'}.get(step,'Read'),
            'tool_input':{'description':str(payload.get('action',''))[:1000],'command':'test' if step=='test' else ''},
            'message':str(payload.get('message',''))[:20000],'last_assistant_message':str(payload.get('message',''))[:20000]}
