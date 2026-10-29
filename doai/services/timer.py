"""Monotonic timer state, independent of Qt and wall-clock changes."""
import time
import threading


class TimerService:
    def __init__(self,clock=time.monotonic):
        self.clock=clock;self.lock=threading.RLock();self.mode='countdown';self.running=False
        self.duration=25*60;self.accumulated=0.;self.started=0.;self.phase='work';self.cycles=0

    def start(self,mode='countdown',seconds=1500):
        if mode not in ('stopwatch','countdown','pomodoro') or not 1<=seconds<=86400:raise ValueError('invalid_timer')
        with self.lock:
            self.mode=mode;self.duration=1500 if mode=='pomodoro' else seconds
            self.accumulated=0.;self.started=self.clock();self.running=True;self.phase='work';self.cycles=0
        return self.snapshot()

    def pause(self):
        with self.lock:
            if self.running:self.accumulated+=self.clock()-self.started;self.running=False

    def resume(self):
        with self.lock:
            if not self.running:self.started=self.clock();self.running=True

    def stop(self):
        with self.lock:self.running=False;self.accumulated=0

    def snapshot(self):
        with self.lock:
            elapsed=self.accumulated+(self.clock()-self.started if self.running else 0)
            value=elapsed if self.mode=='stopwatch' else max(0,self.duration-elapsed)
            return dict(mode=self.mode,running=self.running,seconds=int(value),text=f'{int(value)//60:02d}:{int(value)%60:02d}',phase=self.phase)

    def tick(self):
        with self.lock:
            elapsed=self.accumulated+(self.clock()-self.started if self.running else 0)
            if not self.running or self.mode=='stopwatch' or elapsed<self.duration:return False
            if self.mode=='pomodoro':
                if self.phase=='work':self.cycles+=1;self.phase='break_time';self.duration=900 if self.cycles%4==0 else 300
                else:self.phase='work';self.duration=1500
                self.started=self.clock();self.accumulated=0
            else:self.running=False;self.accumulated=self.duration
            return True
