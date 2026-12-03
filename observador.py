from abc import ABC, abstractmethod


class CallObserver(ABC):
    @abstractmethod
    def on_remote_frame(self, frame_bgr):
        pass

    @abstractmethod
    def on_local_frame(self, frame_bgr):
        pass

    @abstractmethod
    def on_status_change(self, message: str):
        pass

    @abstractmethod
    def on_user_list(self, users: list):
        pass

    @abstractmethod
    def on_incoming_call(self, from_user: str, peer_ip: str, peer_port: int):
        pass

    @abstractmethod
    def on_call_accepted(self, from_user: str, peer_ip: str, peer_port: int):
        pass

    @abstractmethod
    def on_call_rejected(self, from_user: str):
        pass

    @abstractmethod
    def on_call_ended(self, from_user: str):
        pass

    @abstractmethod
    def on_chat_message(self, from_user: str, text: str):
        pass