# Proyecto---Redes---Videollamada

**Proyecto Semestral de Redes de Computadora — 2026**  
**Universidad Tecnológica de Panamá (UTP)**  
**Autores:** Solin Rodriguez | Jonathan Lasso

---

## Descripción General

Aplicación de escritorio de videollamada desarrollada en Python que implementa una **arquitectura híbrida de red (TCP + UDP)** para la comunicación en tiempo real entre pares (*peer-to-peer* asistido por servidor de señalización):

* **Canal de Control y Señalización (TCP):** Gestiona el registro de usuarios, inicio de sesión, listado de usuarios conectados en línea, solicitudes/aceptación/rechazo/finalización de llamadas y mensajería de chat en tiempo real.
* **Canal Multimedia (UDP):** Transmite flujos de audio (PCM mediante `PyAudio`) y video (fotogramas comprimidos en JPEG y fragmentados en datagramas UDP mediante `OpenCV`) con baja latencia.

---

## Estructura del Proyecto

```text
proyecto_videollamada/
├── main.py          # Interfaz gráfica de usuario (Tkinter) y patrón Observer
├── facade.py        # Fachada que coordina los subsistemas TCP y UDP
├── observador.py    # Interfaz CallObserver para eventos asíncronos hacia la GUI
├── udp_audio.py     # Subsistema de captura, envío y reproducción de audio por UDP
├── udp_video.py     # Subsistema de captura, fragmentación y reconstrucción de video por UDP
└── .gitignore       # Exclusiones del repositorio (.venv, __pycache__, temporales)
```

---

## Todo lo que se debe instalar (Requisitos del Sistema y Python)

Para ejecutar el proyecto correctamente en Linux se necesitan **tres grupos de componentes**: herramientas base/GUI, librerías nativas de audio/video y paquetes de Python dentro de un entorno virtual.

### 1. Dependencias del Sistema Operativo (Linux)

Antes de instalar los paquetes de Python, instala las dependencias nativas del sistema para que funcionen la interfaz gráfica (`Tkinter`), el audio (`PortAudio` / `ALSA` / `PulseAudio` o `PipeWire`) y el video (`V4L2`):

#### En Rocky Linux 9 / RHEL / Fedora:
```bash
sudo dnf update -y
sudo dnf install -y \
  git \
  python3 \
  python3-pip \
  python3-devel \
  python3-tkinter \
  gcc \
  gcc-c++ \
  make \
  portaudio \
  portaudio-devel \
  alsa-utils \
  v4l-utils
```

#### En Ubuntu / Debian:
```bash
sudo apt update
sudo apt install -y \
  git \
  python3 \
  python3-venv \
  python3-pip \
  python3-dev \
  python3-tk \
  build-essential \
  libportaudio2 \
  portaudio19-dev \
  alsa-utils \
  v4l-utils
```

> **¿Para qué sirve cada dependencia del sistema?**
> * `python3-tkinter` / `python3-tk`: Necesario para renderizar la ventana de escritorio (`tkinter`).
> * `portaudio` / `portaudio-devel` / `portaudio19-dev`: Librería C indispensable para compilar e instalar `PyAudio`.
> * `gcc` / `build-essential` / `python3-devel`: Compilador y cabeceras de C requeridas al instalar `PyAudio` con `pip`.
> * `alsa-utils` y `v4l-utils`: Utilidades de diagnóstico para verificar micrófono (`arecord -l`) y cámara (`v4l2-ctl --list-devices`).

---

### 2. Clonar el Repositorio y Crear el Entorno Virtual

```bash
git clone https://github.com/antony1246c/Proyecto---Redes---Videollamada.git
cd Proyecto---Redes---Videollamada

python3 -m venv .venv
source .venv/bin/activate
```

Actualiza `pip`, `setuptools` y `wheel` dentro del entorno virtual:

```bash
pip install --upgrade pip setuptools wheel
```

---

### 3. Dependencias de Python (Librerías necesarias)

Con el entorno virtual `.venv` activado, instala todas las librerías requeridas por el proyecto:

```bash
pip install opencv-python pillow pyaudio numpy
```

| Librería Python | Versión recomendada | Función en el proyecto |
| :--- | :--- | :--- |
| `opencv-python` | `>= 4.8.0` | Captura de webcam (`V4L2`), redimensionamiento, espejo y codificación/decodificación JPEG. |
| `pillow` | `>= 10.0.0` | Conversión de arreglos de imagen a `ImageTk.PhotoImage` para mostrar video en Tkinter. |
| `pyaudio` | `>= 0.2.13` | Captura de voz desde el micrófono y reproducción de audio entrante en tiempo real. |
| `numpy` | `>= 1.24.0` | Manipulación de matrices de fotogramas y reconstrucción de buffers de video UDP. |

*(Opcional)* Si deseas guardar la lista exacta de dependencias instaladas en tu entorno:

```bash
pip freeze > requirements.txt
```

---

## Verificación Rápida antes de Ejecutar

Antes de iniciar la videollamada, puedes comprobar que tu entorno tenga todo listo:

1. **Verificar paquetes de Python:**
   ```bash
   python3 -c "import tkinter, cv2, PIL, pyaudio, numpy; print('Todas las dependencias funcionan correctamente')"
   ```
2. **Verificar micrófono en Linux (opcional):**
   ```bash
   arecord -l
   ```
3. **Verificar cámara en Linux (opcional):**
   ```bash
   v4l2-ctl --list-devices
   ```
   *(Si no tienes webcam conectada, la aplicación genera automáticamente un cuadro de prueba `"SIN CAMARA"` para que puedas probar la transmisión UDP).*

---

## Ejecución

1. Asegúrate de que el **servidor TCP de señalización** esté encendido y accesible desde la red.
2. Activa el entorno virtual si aún no lo está:
   ```bash
   source .venv/bin/activate
   ```
3. Inicia la aplicación cliente:
   ```bash
   python3 main.py
   ```
4. En la ventana de inicio de sesión:
   * Ingresa la **IP del Servidor TCP**.
   * Define tu **Puerto UDP Local** (por ejemplo, `5005`; si pruebas dos clientes en la misma PC, usa puertos distintos como `5005` y `5006`).
   * Registra un usuario nuevo o inicia sesión con tus credenciales.
5. Selecciona un usuario conectado de la lista y presiona **Llamar Seleccionado** para iniciar la videollamada y el chat.

---

## Licencia

Proyecto académico desarrollado para fines educativos en la **Universidad Tecnológica de Panamá (UTP)** — 2026.
