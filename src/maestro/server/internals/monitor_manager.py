import os
import sys
import subprocess
import psutil
import shutil
from pathlib import Path

# Percorsi temporanei condivisi
MONITOR_FLAG = Path("/tmp/maestro_output_monitor.pid")
MONITOR_INPUT = Path("/tmp/maestro_monitor_input.txt")


def start_monitor_if_needed():
    """
    Avvia il monitor solo se non è già attivo.
    Restituisce True se ne ha avviato uno nuovo, False se esiste già.
    """
    # 🔹 1️⃣ Controlla se il monitor è già in esecuzione
    if MONITOR_FLAG.exists():
        try:
            pid = int(MONITOR_FLAG.read_text().strip())
            if psutil.pid_exists(pid):
                return False  # già attivo
        except Exception:
            pass

    # 🔹 2️⃣ Determina il percorso corretto di output_monitor.py
    project_root = Path(__file__).resolve().parents[4]  # torna fino alla root "maestro"
    monitor_script = project_root / "output_monitor.py"

    if not monitor_script.exists():
        print(f"❌ ERRORE: impossibile trovare output_monitor.py in {monitor_script}")
        return False

    # 🔹 3️⃣ Trova un terminale compatibile
    terminal_cmd = (
        shutil.which("konsole")
        or shutil.which("gnome-terminal")
        or shutil.which("x-terminal-emulator")
        or shutil.which("xfce4-terminal")
        or shutil.which("lxterminal")
        or shutil.which("mate-terminal")
    )

    # 🔹 4️⃣ Avvia il monitor in un nuovo terminale che resta aperto
    if terminal_cmd:
        # Caso Konsole
        if "konsole" in terminal_cmd:
            process = subprocess.Popen([
                terminal_cmd,
                "-e",
                f"bash -c 'python3 {monitor_script}; echo \"\\n[Press Ctrl+C to close]\"; exec bash'"
            ], start_new_session=True)

        # Caso Gnome / XFCE / LXTerminal
        elif any(t in terminal_cmd for t in ["gnome", "xfce4", "lxterminal", "mate"]):
            process = subprocess.Popen([
                terminal_cmd,
                "--",
                "bash",
                "-c",
                f"python3 {monitor_script}; echo '\\n[Press Ctrl+C to close]'; exec bash"
            ], start_new_session=True)

        # Caso generico fallback
        else:
            process = subprocess.Popen([
                "bash",
                "-c",
                f"python3 {monitor_script}; echo '\\n[Press Ctrl+C to close]'; exec bash"
            ], start_new_session=True)
    else:
        # Nessun terminale disponibile → fallback headless
        process = subprocess.Popen(
            [sys.executable, str(monitor_script)],
            preexec_fn=os.setpgrp,
        )

    # 🔹 5️⃣ Registra il PID per future verifiche
    MONITOR_FLAG.write_text(str(process.pid))
    return True


def notify_monitor(dag_id: str, execution_id: str):
    """
    Invia i nuovi parametri al monitor attivo tramite file condiviso.
    """
    msg = f"{dag_id}:{execution_id}\n"
    with MONITOR_INPUT.open("a") as f:
        f.write(msg)
