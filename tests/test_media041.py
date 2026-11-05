from threading import Event
from PySide6.QtCore import QEventLoop,QTimer
from doai.island import IslandController

def test_media_does_not_wait_for_ai_worker(qt_app):
 b=IslandController(qt_app,integration=False);b.clock.stop();b.pool.waitForDone(5000);qt_app.processEvents()
 b.pool.setMaxThreadCount(1);gate=Event();loop=QEventLoop();seen=[]
 try:
  b.run_job(lambda:gate.wait(5),lambda _:None)
  b.run_media_job(lambda:'ready',lambda value:(seen.append(value),loop.quit()))
  QTimer.singleShot(1500,loop.quit);loop.exec()
  assert seen==['ready'] and not gate.is_set()
 finally:
  gate.set();b.binance.timer.stop();b.spotify.close();b.pool.waitForDone(5000);b.media_pool.waitForDone(5000)
