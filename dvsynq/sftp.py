"""One SFTP connection for many things at once: the panel, transfers, the editor and Brain.

paramiko's client gives the answer to whoever reads next. When two threads ask at the same moment, one of them reads the answer of the
other and throws it away, and the other waits for ever. Here every answer goes to the one who asked, and what is sent is never mixed.
"""
from __future__ import annotations

import socket
import threading

import paramiko
from paramiko.message import Message
from paramiko.sftp import CMD_STATUS
from paramiko.ssh_exception import SSHException

SILENCE = 120                    # seconds without any answer: the connection counts as dead, and the next action opens a new one


class SharedSFTP(paramiko.SFTPClient):
    def __init__(self, sock):
        self._sending = threading.Lock()
        self._turn = threading.Condition()
        self._reading, self._round, self._dead = False, 0, ""
        self._answers: dict[int, tuple] = {}               # read by somebody else, waiting for the one who asked
        self._awaited: set[int] = set()
        super().__init__(sock)
        sock.settimeout(SILENCE)

    def _send_packet(self, t, packet):
        with self._sending:
            super()._send_packet(t, packet)

    def _read_response(self, waitfor=None):
        if waitfor is not None:
            self._awaited.add(waitfor)
        try:
            while True:
                with self._turn:
                    seen = self._round
                    while waitfor not in self._answers and self._reading and not self._dead:
                        self._turn.wait(1)
                        if waitfor is None and self._round != seen:      # "one more answer has come", that is all this caller wants
                            return None, None
                    if waitfor in self._answers:
                        t, msg = self._answers.pop(waitfor)
                        break
                    if self._dead:
                        raise SSHException(self._dead)
                    self._reading = True
                try:
                    self._one()
                except (EOFError, OSError) as e:
                    self._dead = "The server did not answer for two minutes" if isinstance(e, socket.timeout) else f"Server connection dropped: {e}"
                    self.sock.close()
                    raise SSHException(self._dead) from e
                finally:
                    with self._turn:
                        self._reading = False
                        self._round += 1
                        self._turn.notify_all()
                if waitfor is None:
                    return None, None
        finally:
            self._awaited.discard(waitfor)
        if t == CMD_STATUS:
            self._convert_status(msg)
        return t, msg

    def _one(self):
        """Reads one answer and gives it to the file it belongs to, or keeps it for the one who asked."""
        t, data = self._read_packet()
        msg = Message(data)
        num = msg.get_int()
        with self._lock:
            owner = self._expecting.pop(num, None)
        if owner is None:                                   # for a file that was closed meanwhile
            return
        if owner is not type(None):
            owner._async_response(t, msg, num)
            return
        with self._turn:
            self._answers[num] = (t, msg)
            if len(self._answers) > 4096:                   # answers nobody asks for, such as those to files closed by the garbage collector
                for k in [k for k in self._answers if k not in self._awaited][:1024]:
                    del self._answers[k]
