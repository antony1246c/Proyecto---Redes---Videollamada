from observador import CallObserver
from cliente_tcp import TCPClientSubsystem
from udp_video import UDPVideoSubsystem
from udp_audio import UDPAudioSubsystem


class VideoCallFacade:
    def __init__(self, observer: CallObserver):
        self.observer = observer
        self.tcp = TCPClientSubsystem(observer)
        self.video = UDPVideoSubsystem(observer)
        self.audio = UDPAudioSubsystem()
        self.current_user = None
        self.local_udp_port = 5005
        self.active_peer = None

    def registrar(self, server_ip: str, username: str, password: str) -> bool:
        return self.tcp.register(server_ip, username, password)

    def login(self, server_ip: str, username: str, password: str, udp_port: int) -> bool:
        if self.tcp.login(server_ip, username, password, udp_port):
            self.current_user = username
            self.local_udp_port = udp_port
            return True
        return False

    def solicitar_llamada(self, target_user: str):
        self.observer.on_status_change(f"Llamando a {target_user} vía TCP...")
        self.tcp.request_call(target_user)

    def aceptar_llamada(self, caller_user: str, peer_ip: str, peer_port: int):
        self.tcp.accept_call(caller_user)
        self.iniciar_medios_udp(caller_user, peer_ip, peer_port)

    def rechazar_llamada(self, caller_user: str):
        self.tcp.reject_call(caller_user)

    def iniciar_medios_udp(self, peer_user: str, peer_ip: str, peer_port: int):
        self.active_peer = peer_user
        self.video.start(self.local_udp_port, peer_ip, peer_port)
        self.audio.start(self.local_udp_port + 2, peer_ip, peer_port + 2)
        self.observer.on_status_change(
            f"En llamada con {peer_user} ({peer_ip}) | Video UDP:{self.local_udp_port}->{peer_port} | Audio UDP:{self.local_udp_port+2}->{peer_port+2}"
        )

    def enviar_chat(self, text: str):
        if self.active_peer and text.strip():
            self.tcp.send_chat(self.active_peer, text.strip())

    def colgar_llamada(self, notificar_tcp: bool = True):
        if notificar_tcp and self.active_peer:
            self.tcp.hangup(self.active_peer)
        self.active_peer = None
        self.video.stop()
        self.audio.stop()
        self.observer.on_status_change("Llamada finalizada")

    def cerrar_sesion(self):
        self.colgar_llamada(notificar_tcp=True)
        self.tcp.close()