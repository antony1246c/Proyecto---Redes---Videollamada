import json
import socket
import threading
from baseDeDatos import DatabaseSubsystem


class TCPSignalingServer:
    def __init__(self, host="0.0.0.0", port=5000):
        self.host = host
        self.port = port
        self.db = DatabaseSubsystem()
        # {username: {"conn": socket, "ip": str, "udp_port": int}}
        self.online_users = {}
        self.lock = threading.Lock()

    def start(self):
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind((self.host, self.port))
        server_sock.listen(10)
        print(f"[SERVIDOR TCP] Escuchando señalización y BD en {self.host}:{self.port}...")

        try:
            while True:
                conn, addr = server_sock.accept()
                threading.Thread(
                    target=self._handle_client, args=(conn, addr), daemon=True
                ).start()
        except KeyboardInterrupt:
            print("\n[SERVIDOR TCP] Apagando servidor...")
        finally:
            server_sock.close()

    def _send_json(self, conn: socket.socket, payload: dict):
        try:
            data = (json.dumps(payload) + "\n").encode("utf-8")
            conn.sendall(data)
        except OSError:
            pass

    def _broadcast_users(self):
        with self.lock:
            users_list = list(self.online_users.keys())
            connections = [info["conn"] for info in self.online_users.values()]

        msg = {"type": "USER_LIST", "users": users_list}
        for conn in connections:
            self._send_json(conn, msg)

    def _handle_client(self, conn: socket.socket, addr):
        client_ip = addr[0]
        current_user = None
        buffer = ""

        try:
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                buffer += chunk.decode("utf-8")

                # Procesar mensajes delimitados por salto de línea (\n)
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if not line.strip():
                        continue
                    msg = json.loads(line)
                    action = msg.get("action")

                    if action == "REGISTER":
                        ok = self.db.register_user(msg["username"], msg["password"])
                        self._send_json(conn, {"type": "REGISTER_RES", "ok": ok})

                    elif action == "LOGIN":
                        user = msg["username"]
                        pwd = msg["password"]
                        udp_port = int(msg["udp_port"])

                        if self.db.verify_user(user, pwd):
                            with self.lock:
                                self.online_users[user] = {
                                    "conn": conn,
                                    "ip": client_ip,
                                    "udp_port": udp_port,
                                }
                            current_user = user
                            print(f"[TCP] Usuario '{user}' conectado desde {client_ip} (UDP:{udp_port})")
                            self._send_json(conn, {"type": "LOGIN_RES", "ok": True})
                            self._broadcast_users()
                        else:
                            self._send_json(conn, {"type": "LOGIN_RES", "ok": False})

                    elif action == "CALL_REQUEST" and current_user:
                        target = msg["to_user"]
                        with self.lock:
                            caller_info = self.online_users.get(current_user)
                            target_info = self.online_users.get(target)

                        if caller_info and target_info:
                            self._send_json(
                                target_info["conn"],
                                {
                                    "type": "INCOMING_CALL",
                                    "from_user": current_user,
                                    "peer_ip": caller_info["ip"],
                                    "peer_port": caller_info["udp_port"],
                                },
                            )

                    elif action == "CALL_ACCEPT" and current_user:
                        caller = msg["to_user"]
                        with self.lock:
                            callee_info = self.online_users.get(current_user)
                            caller_info = self.online_users.get(caller)

                        if callee_info and caller_info:
                            self.db.log_call(caller, current_user)
                            self._send_json(
                                caller_info["conn"],
                                {
                                    "type": "CALL_ACCEPTED",
                                    "from_user": current_user,
                                    "peer_ip": callee_info["ip"],
                                    "peer_port": callee_info["udp_port"],
                                },
                            )

                    elif action == "CALL_REJECT" and current_user:
                        caller = msg["to_user"]
                        with self.lock:
                            caller_info = self.online_users.get(caller)
                        if caller_info:
                            self._send_json(
                                caller_info["conn"],
                                {"type": "CALL_REJECTED", "from_user": current_user},
                            )

                    elif action == "HANGUP" and current_user:
                        peer = msg["to_user"]
                        with self.lock:
                            peer_info = self.online_users.get(peer)
                        if peer_info:
                            self._send_json(
                                peer_info["conn"],
                                {"type": "CALL_ENDED", "from_user": current_user},
                            )

                    elif action == "CHAT" and current_user:
                        peer = msg["to_user"]
                        text = msg["text"]
                        with self.lock:
                            peer_info = self.online_users.get(peer)
                        if peer_info:
                            self._send_json(
                                peer_info["conn"],
                                {
                                    "type": "CHAT_MSG",
                                    "from_user": current_user,
                                    "text": text,
                                },
                            )
        except (OSError, json.JSONDecodeError):
            pass
        finally:
            if current_user:
                with self.lock:
                    self.online_users.pop(current_user, None)
                print(f"[TCP] Usuario '{current_user}' desconectado.")
                self._broadcast_users()
            conn.close()


if __name__ == "__main__":
    server = TCPSignalingServer("0.0.0.0", 5000)
    server.start()
