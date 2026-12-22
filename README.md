# PORT PLEASE

**Know what's using your ports.**

PORT PLEASE is a local Windows desktop utility for viewing TCP connections and UDP bindings, checking which processes own them, and filtering endpoint information.

## Version 2.0.1

This version replaces the original Tkinter interface with a responsive Qt desktop interface.

- Launches maximized with the standard Windows title bar and window controls.
- View menu supports fullscreen (F11), normal windowed mode (Ctrl+Shift+W), and maximized mode (Ctrl+Shift+M).
- Responsive sidebar, endpoint table, statistics, filters, and integrated endpoint details panel.
- Dedicated application icon, including in the packaged EXE.
- TCP and UDP endpoint enumeration using psutil.
- Search, protocol/state filters, and endpoint copy actions.
- Automatic refresh every 3 seconds, with a manual refresh option.
- Optional confirmed process termination using a normal terminate request (never force-kills).
- No account, telemetry, cloud service or API key.

## Requirements

- Windows 10 or Windows 11.
- Python 3.11 or newer.

## Run from source

1. Extract the project.
2. Double-click `start.bat`.
3. The launcher creates a virtual environment, installs dependencies, and starts PORT PLEASE.

## Build a standalone EXE

On Windows, double-click `build_exe.bat`. The result is:

`dist\PortPlease.exe`

The build uses `assets\port-please.ico` as the Windows application icon. Building the EXE must be done on Windows.

## Permissions and limitations

Windows can restrict visibility into some processes and endpoints. Such rows may show unavailable process information. UDP is connectionless and is displayed as `BOUND`. The application does not request administrator access.

Process termination is optional and requires confirmation. It rechecks the PID/name pair and requests normal termination only; Windows may deny the request.

## License

MIT. See `LICENSE`.
