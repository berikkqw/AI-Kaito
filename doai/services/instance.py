"""One island per user data directory. Repeat launches only reveal its window."""
import hashlib
from PySide6.QtCore import QObject
from PySide6.QtNetwork import QLocalServer,QLocalSocket

class InstanceGuard(QObject):
    def __init__(self,path,parent=None):
        super().__init__(parent)
        self.name='DoAI.Island.'+hashlib.sha256(str(path.resolve()).casefold().encode()).hexdigest()[:24]
        self.server=QLocalServer(self);self.server.setSocketOptions(QLocalServer.UserAccessOption)

    def acquire(self,show):
        self.client=QLocalSocket(self);client=self.client;client.connectToServer(self.name)
        if client.waitForConnected(250):
            # Keep the pipe alive until the primary instance accepts it.
            client.waitForReadyRead(500);return False
        if not self.server.listen(self.name):return False
        def connected():
            socket=self.server.nextPendingConnection()
            if socket:
                show();socket.write(b'ok');socket.flush()
                socket.disconnected.connect(socket.deleteLater);socket.disconnectFromServer()
        self.server.newConnection.connect(connected);return True
