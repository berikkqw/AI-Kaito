"""Create synthetic remembered-login fixture for frozen startup verification."""
import sys,os,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
from doai.services.accounts import AccountStore
from doai.config import Config,save_config
folder=ROOT/'.test-data/remembered-boot';folder.mkdir(parents=True,exist_ok=True)
os.environ['DOAI_DATA_DIR']=str(folder)
store=AccountStore(folder)
try:uid=store.register('Demo User','demo@example.test','Demo-password-123','Demo-password-123')
except ValueError:uid=store.login('demo@example.test','Demo-password-123')
store.remember(uid)
cfg=Config();cfg.name='Demo';cfg.provider='demo';cfg.active_agent='demo';cfg.wake_word_enabled=False;cfg.voice_enabled=False;cfg.dictation_enabled=False;cfg.screen_monitor_enabled=False;cfg.startup_briefing=False;cfg.clipboard_enabled=False;cfg.save_history=True
save_config(cfg)
print('Synthetic session prepared; real user account unchanged.')
