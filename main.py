import tkinter as tk
from tkinter import messagebox
import cv2
from PIL import Image, ImageTk
from observador import CallObserver
from facade import VideoCallFacade


class DesktopGUI(CallObserver):
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Videollamada Híbrida TCP + UDP - Rocky Linux 9")
        self.root.geometry("920x630")
        self.root.configure(bg="#18181B")

        self.facade = VideoCallFacade(self)
        self.is_calling = False
        self.online_users = []
        self.preview_cap = None
        self.preview_after_id = None
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._build_login_view()

    def _on_close(self):
        self._stop_local_preview()
        try:
            self.facade.cerrar_sesion()
        except Exception as exc:
            print(f"[GUI] Error cerrando sesión: {exc}")
        try:
            self.root.destroy()
        except Exception:
            pass

    # --- Métodos del Observador (Actualizan la ventana de forma segura) ---
    def on_status_change(self, message: str):
        self.root.after(0, lambda msg=message: self._set_status(msg))

    def _set_status(self, message: str):
        if hasattr(self, "lbl_status") and self.lbl_status.winfo_exists():
            self.lbl_status.config(text=message)

    def on_remote_frame(self, frame_bgr):
        if self.is_calling:
            self.root.after(0, lambda f=frame_bgr: self._draw_remote(f))

    def on_local_frame(self, frame_bgr):
        if self.is_calling:
            self.root.after(0, lambda f=frame_bgr: self._draw_local(f))

    def _draw_remote(self, frame_bgr):
        if not self.is_calling or not hasattr(self, "lbl_remote") or not self.lbl_remote.winfo_exists():
            return
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        resized = cv2.resize(rgb, (580, 440))
        img = ImageTk.PhotoImage(image=Image.fromarray(resized))
        self.lbl_remote.imgtk = img
        self.lbl_remote.configure(image=img, text="")

    def _draw_local(self, frame_bgr):
        if not hasattr(self, "lbl_local") or not self.lbl_local.winfo_exists():
            return
        frame_mirror = cv2.flip(frame_bgr, 1)
        rgb = cv2.cvtColor(frame_mirror, cv2.COLOR_BGR2RGB)
        resized = cv2.resize(rgb, (230, 165))
        img = ImageTk.PhotoImage(image=Image.fromarray(resized))
        self.lbl_local.imgtk = img
        self.lbl_local.configure(image=img, text="", width=230, height=165)

    # --- Vista previa local cuando no hay llamada activa ---
    def _start_local_preview(self):
        if self.is_calling or self.preview_cap is not None:
            return
        cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
        if not cap.isOpened():
            cap.release()
            return
        self.preview_cap = cap
        self._update_local_preview()

    def _update_local_preview(self):
        if self.is_calling or self.preview_cap is None or not self.preview_cap.isOpened():
            self._stop_local_preview()
            return
        ret, frame = self.preview_cap.read()
        if ret and frame is not None:
            self._draw_local(frame)
        self.preview_after_id = self.root.after(33, self._update_local_preview)

    def _stop_local_preview(self):
        if self.preview_after_id is not None:
            try:
                self.root.after_cancel(self.preview_after_id)
            except Exception:
                pass
            self.preview_after_id = None
        if self.preview_cap is not None:
            try:
                self.preview_cap.release()
            except Exception:
                pass
            self.preview_cap = None

    def on_user_list(self, users: list):
        self.online_users = [u for u in users if u != self.facade.current_user]
        self.root.after(0, self._refresh_user_listbox)

    def _refresh_user_listbox(self):
        if hasattr(self, "list_users") and self.list_users.winfo_exists():
            self.list_users.delete(0, tk.END)
            for u in self.online_users:
                self.list_users.insert(tk.END, u)

    def on_incoming_call(self, from_user: str, peer_ip: str, peer_port: int):
        self.root.after(0, lambda: self._prompt_incoming_call(from_user, peer_ip, peer_port))

    def _prompt_incoming_call(self, from_user: str, peer_ip: str, peer_port: int):
        if self.is_calling:
            self.facade.rechazar_llamada(from_user)
            return
        aceptar = messagebox.askyesno(
            "Llamada Entrante (TCP)",
            f"El usuario '{from_user}' ({peer_ip}) te está llamando.\n¿Deseas aceptar?",
        )
        if aceptar:
            self._stop_local_preview()
            self.is_calling = True
            self.btn_call.config(text="Colgar", bg="#EF4444")
            self.facade.aceptar_llamada(from_user, peer_ip, peer_port)
        else:
            self.facade.rechazar_llamada(from_user)

    def on_call_accepted(self, from_user: str, peer_ip: str, peer_port: int):
        self.root.after(0, lambda: self._start_outgoing_call(from_user, peer_ip, peer_port))

    def _start_outgoing_call(self, from_user: str, peer_ip: str, peer_port: int):
        self._stop_local_preview()
        self.is_calling = True
        self.btn_call.config(text="Colgar", bg="#EF4444")
        self.facade.iniciar_medios_udp(from_user, peer_ip, peer_port)

    def on_call_rejected(self, from_user: str):
        self.root.after(
            0,
            lambda u=from_user: (
                self._set_status(f"{u} rechazó la llamada."),
                messagebox.showinfo("Llamada rechazada", f"{u} rechazó la llamada."),
            ),
        )

    def on_call_ended(self, from_user: str):
        self.root.after(0, lambda u=from_user: self._end_call_ui(f"Llamada finalizada por {u}"))

    def on_chat_message(self, from_user: str, text: str):
        self.root.after(0, lambda u=from_user, t=text: self._append_chat(f"{u}: {t}"))

    # --- Vistas de la Ventana ---
    def _clear(self):
        self._stop_local_preview()
        for widget in self.root.winfo_children():
            widget.destroy()

    def _build_login_view(self):
        self._clear()
        card = tk.Frame(self.root, bg="#27272A", padx=35, pady=30)
        card.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            card, text="Videollamada TCP + UDP", font=("Sans", 16, "bold"), fg="#F4F4F5", bg="#27272A"
        ).pack(pady=(0, 15))

        tk.Label(card, text="IP Servidor TCP:", fg="#A1A1AA", bg="#27272A").pack(anchor="w")
        self.ent_server = tk.Entry(card, width=28, font=("Sans", 10))
        self.ent_server.insert(0, "100.119.148.43")
        self.ent_server.pack(pady=4)

        tk.Label(card, text="Mi Puerto UDP Local:", fg="#A1A1AA", bg="#27272A").pack(anchor="w")
        self.ent_udp_port = tk.Entry(card, width=28, font=("Sans", 10))
        self.ent_udp_port.insert(0, "5005")
        self.ent_udp_port.pack(pady=4)

        tk.Label(card, text="Usuario:", fg="#A1A1AA", bg="#27272A").pack(anchor="w")
        self.ent_user = tk.Entry(card, width=28, font=("Sans", 10))
        self.ent_user.pack(pady=4)

        tk.Label(card, text="Contraseña:", fg="#A1A1AA", bg="#27272A").pack(anchor="w")
        self.ent_pass = tk.Entry(card, width=28, show="*", font=("Sans", 10))
        self.ent_pass.pack(pady=4)

        btns = tk.Frame(card, bg="#27272A")
        btns.pack(pady=15)

        tk.Button(
            btns, text="Ingresar", bg="#10B981", fg="white", width=11, command=self._handle_login
        ).pack(side="left", padx=5)
        tk.Button(
            btns, text="Registrar", bg="#3F3F46", fg="white", width=11, command=self._handle_register
        ).pack(side="left", padx=5)

    def _handle_login(self):
        srv = self.ent_server.get().strip()
        u = self.ent_user.get().strip()
        p = self.ent_pass.get().strip()
        try:
            udp_port = int(self.ent_udp_port.get().strip())
        except ValueError:
            messagebox.showerror("Error", "El puerto UDP debe ser un número entero.")
            return

        if self.facade.login(srv, u, p, udp_port):
            self._build_call_view()
        else:
            messagebox.showerror("Error", "No se pudo iniciar sesión (revisa credenciales o el servidor TCP).")

    def _handle_register(self):
        srv = self.ent_server.get().strip()
        u = self.ent_user.get().strip()
        p = self.ent_pass.get().strip()
        if u and p and self.facade.registrar(srv, u, p):
            messagebox.showinfo("Éxito", "Usuario registrado en la base de datos central.")
        else:
            messagebox.showerror("Error", "No se pudo registrar (usuario existente o servidor TCP apagado).")

    def _build_call_view(self):
        self._clear()

        bar = tk.Frame(self.root, bg="#27272A", pady=10, padx=12)
        bar.pack(fill="x")

        tk.Label(
            bar,
            text=f"Usuario: {self.facade.current_user} | Puerto UDP: {self.facade.local_udp_port}",
            fg="#10B981",
            bg="#27272A",
            font=("Sans", 10, "bold"),
        ).pack(side="left")

        self.btn_call = tk.Button(
            bar, text="Llamar Seleccionado", bg="#10B981", fg="white", command=self._toggle_call
        )
        self.btn_call.pack(side="right")

        stage = tk.Frame(self.root, bg="#18181B")
        stage.pack(expand=True, fill="both", padx=12, pady=12)

        self.lbl_remote = tk.Label(
            stage, bg="#09090B", fg="#71717A", text="Selecciona un usuario conectado y presiona Llamar"
        )
        self.lbl_remote.pack(side="left", expand=True, fill="both", padx=(0, 10))

        right = tk.Frame(stage, bg="#18181B", width=240)
        right.pack(side="right", fill="y")

        tk.Label(right, text="Cámara Local", fg="#A1A1AA", bg="#18181B").pack(anchor="w")
        self.lbl_local = tk.Label(right, bg="#09090B", width=32, height=9, text="Sin video local", fg="#71717A")
        self.lbl_local.pack(pady=(2, 8))

        tk.Label(right, text="Usuarios en Línea (TCP):", fg="#A1A1AA", bg="#18181B").pack(anchor="w")
        self.list_users = tk.Listbox(right, height=4, bg="#27272A", fg="#F4F4F5", borderwidth=0)
        self.list_users.pack(fill="x", pady=(2, 8))
        self.root.after(100, self._refresh_user_listbox)

        tk.Label(right, text="Chat en Llamada (TCP):", fg="#A1A1AA", bg="#18181B").pack(anchor="w")
        self.txt_chat = tk.Text(right, height=6, width=28, bg="#27272A", fg="#E4E4E7", state="disabled")
        self.txt_chat.pack(fill="x", pady=(2, 4))

        chat_bar = tk.Frame(right, bg="#18181B")
        chat_bar.pack(fill="x")
        self.ent_chat = tk.Entry(chat_bar, bg="#27272A", fg="white")
        self.ent_chat.pack(side="left", expand=True, fill="x", padx=(0, 4))
        self.ent_chat.bind("<Return>", lambda _: self._send_chat_msg())
        tk.Button(chat_bar, text="Enviar", bg="#3F3F46", fg="white", command=self._send_chat_msg).pack(
            side="right"
        )

        self.lbl_status = tk.Label(
            self.root, text="Conectado al servidor TCP", bg="#27272A", fg="#A1A1AA", anchor="w", padx=12
        )
        self.lbl_status.pack(fill="x", side="bottom")

        self.root.after(200, self._start_local_preview)

    def _toggle_call(self):
        if not self.is_calling:
            sel = self.list_users.curselection()
            if not sel:
                messagebox.showwarning("Atención", "Selecciona un usuario en línea de la lista.")
                return
            target_user = self.list_users.get(sel[0])
            self.facade.solicitar_llamada(target_user)
        else:
            self.facade.colgar_llamada(notificar_tcp=True)
            self._end_call_ui("Llamada finalizada")

    def _end_call_ui(self, status_msg: str):
        self.is_calling = False
        if hasattr(self, "btn_call") and self.btn_call.winfo_exists():
            self.btn_call.config(text="Llamar Seleccionado", bg="#10B981")
        if hasattr(self, "lbl_remote") and self.lbl_remote.winfo_exists():
            self.lbl_remote.config(image="", text=status_msg)
            self.lbl_remote.imgtk = None
        if hasattr(self, "lbl_local") and self.lbl_local.winfo_exists():
            self.lbl_local.config(image="", text="Sin video local", width=32, height=9)
            self.lbl_local.imgtk = None
        self._set_status(status_msg)
        self.root.after(400, self._start_local_preview)

    def _send_chat_msg(self):
        text = self.ent_chat.get().strip()
        if text and self.is_calling:
            self.facade.enviar_chat(text)
            self._append_chat(f"Yo: {text}")
            self.ent_chat.delete(0, tk.END)

    def _append_chat(self, line: str):
        if hasattr(self, "txt_chat") and self.txt_chat.winfo_exists():
            self.txt_chat.config(state="normal")
            self.txt_chat.insert(tk.END, line + "\n")
            self.txt_chat.see(tk.END)
            self.txt_chat.config(state="disabled")


if __name__ == "__main__":
    root = tk.Tk()
    app = DesktopGUI(root)
    root.mainloop()
