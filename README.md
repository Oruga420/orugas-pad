# Orugas Pad

Configura con drag and drop un teclado de atajos USB de 6 teclas y perilla en Windows. Arrastras una acción encima de otra tecla, se intercambian y el cambio queda guardado al instante.

![Ventana de Orugas Pad](docs/orugas-pad.png)

Funciona con teclados CH57x que Windows identifica como USB `1189:8890`. La app solo responde a ese teclado, así que tu teclado normal no se ve afectado.

## Instalar

Necesitas Windows 10 u 11 y Python 3.12. Desde la carpeta del proyecto, en PowerShell:

```powershell
python -m pip install -r requirements.txt
python usb.py --instalar
New-Item -ItemType Directory -Force "$env:LOCALAPPDATA\OrugasPad" | Out-Null
Copy-Item config\teclas.json "$env:LOCALAPPDATA\OrugasPad\teclas.json"
python main.py
```

- `usb.py --instalar` graba F13 a F18 en los botones 1 a 6 de la primera capa del teclado. **Reemplaza lo que tengan esos botones**, y el teclado no permite leer lo anterior para respaldarlo. Solo hace falta una vez.
- `Copy-Item` carga la distribución incluida en este repo y reemplaza la que ya tuvieras. Sin ese paso, la app arranca con el orden de fábrica.
- Para dejarla en la bandeja sin abrir la ventana, usa `pythonw main.py --tray`.

## Distribución incluida

`config/teclas.json` es la configuración en uso. Con la perilla a la derecha:

| Fila | Izquierda | Centro | Derecha |
|---|---|---|---|
| Superior | Escritorio anterior ← | Claude Code | Escritorio siguiente → |
| Inferior | Orugas Cam | Minimizar todo | Oruga Flow |

El archivo es una lista con la acción de cada tecla, de la 1 a la 6: `[1, 2, 0, 3, 5, 4]`.

| Número | Acción | Qué hace | Qué necesita |
|---|---|---|---|
| 0 | Escritorio → | Ctrl + Windows + flecha derecha | Dos escritorios virtuales |
| 1 | Escritorio ← | Ctrl + Windows + flecha izquierda | Dos escritorios virtuales |
| 2 | Claude Code | Abre una terminal nueva con Claude Code | Windows Terminal y Claude Code en `~/.local/bin` |
| 3 | Orugas Cam | Enciende la cámara virtual | [Orugas-Cam](https://github.com/Oruga420/Orugas-Cam) y Chrome |
| 4 | Oruga Flow | Dicta mientras mantienes la tecla | Oruga Flow abierto (no incluido) |
| 5 | Minimizar todo | Windows + M | Nada |

Si falta el programa de una acción, esa tecla muestra un aviso y las demás siguen funcionando.

## Usar

- **Cambiar teclas:** arrastra una tarjeta encima de otra. **Deshacer** revierte el último cambio y **Restablecer** vuelve al orden de fábrica.
- **Probar teclas:** identifica cada tecla física sin ejecutar su acción.
- **Ejecutar desde la ventana:** doble clic en una tarjeta.
- **Cerrar:** al cerrar la ventana, la app sigue en la bandeja. Para detenerla, clic derecho en el icono y **Salir**.

La perilla conserva volumen y play / pausa. La app no la modifica.

## Privacidad

- La app escucha solo F13 a F18 del teclado `1189:8890`. No registra lo que escribes.
- No usa claves ni cuentas. Tu distribución se guarda en `%LOCALAPPDATA%\OrugasPad\teclas.json`.
- Orugas Cam se controla por la interfaz local del equipo (`127.0.0.1`), en un perfil de Chrome separado.

## Código

- `main.py`: ventana, drag and drop, bandeja y acciones.
- `pad.py`: lectura del teclado, envío de atajos y señal de dictado.
- `usb.py`: graba las teclas en el teclado. No se usa en el día a día.
- `cam.py`: enciende Orugas Cam.

El protocolo USB se basa en [ch57x-keyboard-tool](https://github.com/kriomant/ch57x-keyboard-tool/blob/main/src/keyboard/k8890.rs), y el orden físico de los botones en [macropad-rebind](https://github.com/jvspier/macropad-rebind/issues/4).
