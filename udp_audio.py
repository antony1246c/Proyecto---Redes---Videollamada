import socket
import threading
import pyaudio


class UDPAudioSubsystem:
    CHUNK = 1024
    FORMAT = pyaudio.paInt16
    CHANNELS = 1
    RATE = 16000

    def __init__(self):
        self.running = False
        self.audio = None
        self.in_stream = None
        self.out_stream = None
        self.tx_sock = None
        self.rx_sock = None

    def _open_input_stream(self):
        default_idx = None
        try:
            default_idx = self.audio.get_default_input_device_info().get("index")
        except Exception:
            pass

        candidate_indices = []
        if default_idx is not None:
            candidate_indices.append(default_idx)
        for i in range(self.audio.get_device_count()):
            info = self.audio.get_device_info_by_index(i)
            if info.get("maxInputChannels", 0) > 0 and i not in candidate_indices:
                candidate_indices.append(i)

        for dev_idx in candidate_indices:
            info = self.audio.get_device_info_by_index(dev_idx)
            rates = [int(self.RATE), int(info.get("defaultSampleRate", 44100)), 44100, 48000]
            for rate in dict.fromkeys(r for r in rates if r > 0):
                try:
                    stream = self.audio.open(
                        format=self.FORMAT,
                        channels=self.CHANNELS,
                        rate=rate,
                        input=True,
                        input_device_index=dev_idx,
                        frames_per_buffer=self.CHUNK,
                    )
                    print(f"[Audio] Mic activo en dispositivo {dev_idx} ({info.get('name')}) @ {rate} Hz")
                    return stream
                except Exception as exc:
                    print(f"[Audio] Omitiendo entrada {dev_idx} @ {rate} Hz: {exc}")
        return None

    def _open_output_stream(self):
        default_idx = None
        try:
            default_idx = self.audio.get_default_output_device_info().get("index")
        except Exception:
            pass

        candidate_indices = []
        if default_idx is not None:
            candidate_indices.append(default_idx)
        for i in range(self.audio.get_device_count()):
            info = self.audio.get_device_info_by_index(i)
            if info.get("maxOutputChannels", 0) > 0 and i not in candidate_indices:
                candidate_indices.append(i)

        for dev_idx in candidate_indices:
            info = self.audio.get_device_info_by_index(dev_idx)
            rates = [int(self.RATE), int(info.get("defaultSampleRate", 44100)), 44100, 48000]
            for rate in dict.fromkeys(r for r in rates if r > 0):
                try:
                    stream = self.audio.open(
                        format=self.FORMAT,
                        channels=self.CHANNELS,
                        rate=rate,
                        output=True,
                        output_device_index=dev_idx,
                        frames_per_buffer=self.CHUNK,
                    )
                    print(f"[Audio] Salida activa en dispositivo {dev_idx} ({info.get('name')}) @ {rate} Hz")
                    return stream
                except Exception as exc:
                    print(f"[Audio] Omitiendo salida {dev_idx} @ {rate} Hz: {exc}")
        return None

    def start(self, local_audio_port: int, remote_ip: str, remote_audio_port: int):
        self.running = True
        self.tx_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.rx_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.rx_sock.bind(("0.0.0.0", local_audio_port))
        self.rx_sock.settimeout(0.5)

        try:
            self.audio = pyaudio.PyAudio()
            self.in_stream = self._open_input_stream()
            if self.in_stream is not None:
                threading.Thread(
                    target=self._send_loop, args=(remote_ip, remote_audio_port), daemon=True
                ).start()
            else:
                print("[Audio] No se pudo abrir ningún micrófono.")

            self.out_stream = self._open_output_stream()
            if self.out_stream is not None:
                threading.Thread(target=self._recv_loop, daemon=True).start()
            else:
                print("[Audio] No se pudo abrir ningún dispositivo de salida.")
        except Exception as exc:
            print(f"[Audio] Error inicializando PyAudio: {exc}")

    def _send_loop(self, remote_ip: str, remote_audio_port: int):
        while self.running and self.in_stream is not None:
            try:
                pcm_data = self.in_stream.read(self.CHUNK, exception_on_overflow=False)
                if self.tx_sock is not None:
                    self.tx_sock.sendto(pcm_data, (remote_ip, remote_audio_port))
            except Exception as exc:
                print(f"[Audio] Error en _send_loop: {exc}")
                break

    def _recv_loop(self):
        while self.running and self.out_stream is not None and self.rx_sock is not None:
            try:
                data, _ = self.rx_sock.recvfrom(4096)
                if data and self.out_stream is not None:
                    self.out_stream.write(data)
            except socket.timeout:
                continue
            except Exception as exc:
                print(f"[Audio] Error en _recv_loop: {exc}")
                break

    def stop(self):
        self.running = False
        for stream in (
            getattr(self, "in_stream", None),
            getattr(self, "out_stream", None),
        ):
            if stream is not None:
                try:
                    stream.stop_stream()
                    stream.close()
                except Exception as exc:
                    print(f"[Audio] Error cerrando stream: {exc}")
        self.in_stream = None
        self.out_stream = None

        if getattr(self, "audio", None) is not None:
            try:
                self.audio.terminate()
            except Exception as exc:
                print(f"[Audio] Error terminando PyAudio: {exc}")
            self.audio = None

        for sock in (
            getattr(self, "tx_sock", None),
            getattr(self, "rx_sock", None),
        ):
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
        self.tx_sock = None
        self.rx_sock = None
