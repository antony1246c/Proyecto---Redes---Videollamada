import json
import socket
import threading
from observador import CallObserver


class TCPClientSubsystem:
    def __init__(self, observer: CallObserver):
        self.observer = observer
        self.sock = None
        self.running = False
        self.connected_server = None
        self._send_lock = threading.Lock()
        self._req_event = threading.Event()
        self._req_response = None

    def connect(self, server_ip: str, server_port: int = 5000) -> bool:
        if self.running and self.connected_server == (server_ip, server_port):
            return True
        self.close()
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5.0)
            self.sock.connect((server_ip, server_port))
            self.sock.settimeout(None)
            self.running = True
            self.connected_server = (server_ip, server_port)
            threading.Thread(target=self._recv_loop, daemon=True).start()
            return True
        except OSError:
            self.sock = None
            return False

    def _send(self, payload: dict):
        if not self.sock:
            return
        with self._send_lock:
            try:
                data = (json.dumps(payload) + "\n").encode("utf-8")
                self.sock.sendall(data)
            except OSError:
                pass

    def _send_and_wait(self, payload: dict) -> dict:
        self._req_response = None
        self._req_event.clear()
        self._send(payload)
        if self._req_event.wait(timeout=5.0):
            return self._req_response or {}
        return {}

    def register(self, server_ip: str, username: str, password: str) -> bool:
        if not self.connect(server_ip):
            return False
        res = self._send_and_wait(
            {"action": "REGISTER", "username": username, "password": password}
        )
        return bool(res.get("ok"))

    def login(self, server_ip: str, username: str, password: str, udp_port: int) -> bool:
        if not self.connect(server_ip):
            return False
        res = self._send_and_wait(
            {
                "action": "LOGIN",
                "username": username,
                "password": password,
                "udp_port": udp_port,
            }
        )
        return bool(res.get("ok"))

    def request_call(self, target_user: str):
        self._send({"action": "CALL_REQUEST", "to_user": target_user})

    def accept_call(self, caller_user: str):
        self._send({"action": "CALL_ACCEPT", "to_user": caller_user})

    def reject_call(self, caller_user: str):
        self._send({"action": "CALL_REJECT", "to_user": caller_user})

    def hangup(self, peer_user: str):
        self._send({"action": "HANGUP", "to_user": peer_user})

    def send_chat(self, peer_user: str, text: str):
        self._send({"action": "CHAT", "to_user": peer_user, "text": text})

    def _recv_loop(self):
        buffer = ""
        while self.running and self.sock:
            try:
                chunk = self.sock.recv(4096)
                if not chunk:
                    break
                buffer += chunk.decode("utf-8")

                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if not line.strip():
                        continue
                    msg = json.loads(line)
                    msg_type = msg.get("type")

                    if msg_type in ("REGISTER_RES", "LOGIN_RES"):
                        self._req_response = msg
                        self._req_event.set()
                    elif msg_type == "USER_LIST":
                        self.observer.on_user_list(msg.get("users", []))
                    elif msg_type == "INCOMING_CALL":
                        self.observer.on_incoming_call(
                            msg["from_user"], msg["peer_ip"], int(msg["peer_port"])
                        )
                    elif msg_type == "CALL_ACCEPTED":
                        self.observer.on_call_accepted(
                            msg["from_user"], msg["peer_ip"], int(msg["peer_port"])
                        )
                    elif msg_type == "CALL_REJECTED":
                        self.observer.on_call_rejected(msg["from_user"])
                    elif msg_type == "CALL_ENDED":
                        self.observer.on_call_ended(msg["from_user"])
                    elif msg_type == "CHAT_MSG":
                        self.observer.on_chat_message(msg["from_user"], msg["text"])
            except (OSError, json.JSONDecodeError):
                break
        self.running = False

    def close(self):
        self.running = False
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None
