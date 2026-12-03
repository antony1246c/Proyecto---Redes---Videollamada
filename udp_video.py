import socket
import struct
import threading
import cv2
import numpy as np
from observador import CallObserver


class UDPVideoSubsystem:
    MAX_CHUNK_SIZE = 4096
    HEADER_FORMAT = "!IHH"  # FrameID (4B), TotalChunks (2B), ChunkIndex (2B)
    HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
    PAYLOAD_SIZE = MAX_CHUNK_SIZE - HEADER_SIZE

    def __init__(self, observer: CallObserver):
        self.observer = observer
        self.running = False
        self.tx_sock = None
        self.rx_sock = None
        self.cap = None
        self.frame_id = 0

    def start(self, local_port: int, remote_ip: str, remote_port: int):
        self.running = True
        self.tx_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.rx_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.rx_sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4194304)
        self.rx_sock.bind(("0.0.0.0", local_port))
        self.rx_sock.settimeout(0.5)

        threading.Thread(
            target=self._send_loop, args=(remote_ip, remote_port), daemon=True
        ).start()
        threading.Thread(target=self._recv_loop, daemon=True).start()

    def _send_loop(self, remote_ip: str, remote_port: int):
        self.cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
        has_camera = self.cap.isOpened()

        while self.running:
            if has_camera:
                ret, frame = self.cap.read()
                if not ret or frame is None:
                    continue
                frame = cv2.resize(frame, (480, 360))
            else:
                frame = np.zeros((360, 480, 3), dtype=np.uint8)
                cv2.putText(
                    frame,
                    f"SIN CAMARA - FRAME {self.frame_id}",
                    (60, 180),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 180),
                    2,
                )

            self.observer.on_local_frame(frame)

            _, encoded = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 55])
            data = encoded.tobytes()

            total_bytes = len(data)
            total_chunks = (total_bytes + self.PAYLOAD_SIZE - 1) // self.PAYLOAD_SIZE

            for idx in range(total_chunks):
                start = idx * self.PAYLOAD_SIZE
                end = min(start + self.PAYLOAD_SIZE, total_bytes)
                header = struct.pack(self.HEADER_FORMAT, self.frame_id, total_chunks, idx)
                try:
                    self.tx_sock.sendto(header + data[start:end], (remote_ip, remote_port))
                except OSError:
                    break

            self.frame_id = (self.frame_id + 1) % (2**32)

        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def _recv_loop(self):
        frames_pool = {}
        while self.running:
            try:
                packet, _ = self.rx_sock.recvfrom(65535)
                if len(packet) < self.HEADER_SIZE:
                    continue

                f_id, total_chunks, idx = struct.unpack(
                    self.HEADER_FORMAT, packet[: self.HEADER_SIZE]
                )
                chunk_data = packet[self.HEADER_SIZE :]

                if f_id not in frames_pool:
                    frames_pool[f_id] = {"total": total_chunks, "chunks": {}}
                frames_pool[f_id]["chunks"][idx] = chunk_data

                if len(frames_pool[f_id]["chunks"]) == total_chunks:
                    full_bytes = bytearray()
                    for i in range(total_chunks):
                        full_bytes.extend(frames_pool[f_id]["chunks"][i])
                    del frames_pool[f_id]

                    if len(frames_pool) > 8:
                        oldest = min(frames_pool.keys())
                        del frames_pool[oldest]

                    np_arr = np.frombuffer(full_bytes, dtype=np.uint8)
                    frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
                    if frame is not None:
                        self.observer.on_remote_frame(frame)

            except socket.timeout:
                continue
            except OSError:
                break

    def stop(self):
        self.running = False
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None
        for sock in (self.tx_sock, self.rx_sock):
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
