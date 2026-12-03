# Proyecto---Redes---Videollamada

**Proyecto Semestral de Redes de Computadora — 2026**  
**Universidad Tecnológica de Panamá (UTP)**  
**Autores:** Solin Rodriguez | Jonathan Lasso

## Descripción General

Aplicación de escritorio de videollamada desarrollada en Python que implementa una **arquitectura híbrida de red (TCP + UDP)** para la comunicación en tiempo real entre pares (*peer-to-peer* asistido por servidor de señalización):

* **Canal de Control y Señalización (TCP):** Gestiona el registro de usuarios, inicio de sesión, listado de usuarios conectados en línea, solicitudes/aceptación/rechazo/finalización de llamadas y mensajería de chat en tiempo real.
* **Canal Multimedia (UDP):** Transmite flujos de audio (PCM mediante PyAudio) y video (fotogramas comprimidos en JPEG y fragmentados en datagramas UDP mediante OpenCV) con baja latencia.

## Arquitectura del Proyecto

```text
proyecto_videollamada/
├── main.py          # Interfaz gráfica de usuario (Tkinter) y patrón Observer
├── facade.py        # Fachada que coordina los subsistemas TCP y UDP
├── observador.py    # Interfaz CallObserver para eventos asíncronos hacia la GUI
├── udp_audio.py     # Subsistema de captura, envío y reproducción de audio por UDP
├── udp_video.py     # Subsistema de captura, fragmentación y reconstrucción de video por UDP
└── .gitignore       # Exclusiones del repositorio (.venv, __pycache__, temporales)
```

## Requisitos Previos

* **Sistema Operativo:** Linux (probado en Rocky Linux 9 / distribuciones basadas en Debian/Ubuntu).
* **Python:** 3.10 o superior.
* **Hardware (opcional para pruebas):** Cámara web compatible con V4L2 (`/dev/video0`) y micrófono/altavoces configurados con ALSA, PulseAudio o PipeWire *(si no hay cámara conectada, el sistema genera un cuadro de prueba automáticamente)*.
* **Dependencias de sistema recomendadas (Linux):**
  * `portaudio` (requerido para compilar/ejecutar `PyAudio`)
  * `python3-tk` (interfaz gráfica Tkinter)

En Rocky Linux / Fedora:

```bash
sudo dnf install python3-tkinter portaudio-devel gcc
```

En Ubuntu / Debian:

```bash
sudo apt update && sudo apt install -y python3-tk portaudio19-dev build-essential
```

## Instalación y Configuración

1. **Clonar el repositorio:**

   ```bash
   git clone https://github.com/antony1246c/Proyecto---Redes---Videollamada.git
   cd Proyecto---Redes---Videollamada
   ```

2. **Crear y activar el entorno virtual:**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Instalar las dependencias de Python:**

   ```bash
   pip install opencv-python pillow pyaudio numpy
   ```

## Ejecución

1. Asegúrate de que el **servidor TCP de señalización** esté en ejecución y accesible desde la red.
2. Inicia el cliente de escritorio:

   ```bash
   python3 main.py
   ```

3. En la pantalla de inicio:
   * Ingresa la **IP del Servidor TCP**.
   * Define tu **Puerto UDP Local** (por ejemplo, `5005`, o puertos distintos si pruebas dos clientes en la misma máquina).
   * Registra un usuario nuevo o inicia sesión con tus credenciales.
4. Selecciona un usuario conectado en la lista y presiona **Llamar Seleccionado** para iniciar la transmisión de audio y video por UDP.

## Licencia

Proyecto académico desarrollado para fines educativos en la **Universidad Tecnológica de Panamá (UTP)** — 2026.
