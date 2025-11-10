import os
import sys
import subprocess
import psutil
from pathlib import Path

# Percorsi temporanei condivisi
MONITOR_FLAG = Path("/tmp/maestro_output_monitor.pid")
MONITOR_INPUT = Path("/tmp/maestro_monitor_input.txt")

def start_monitor_if_needed():
    """
    Avvia il monitor solo se non è già attivo.
    Restituisce True se ne ha avviato uno nuovo, False se esiste già.
    """
    if MONITOR_FLAG.exists():
        try:
            pid = int(MONITOR_FLAG.read_text().strip())
            if psutil.pid_exists(pid):
                # Monitor già attivo
                return False
        except Exception:
            # In caso di file PID corrotto, lo ignoriamo
            pass

    # Calcola il percorso assoluto del monitor
    monitor_script = Path(__file__).resolve().parent / "output_monitor.py"

    # Avvia il monitor in background
    process = subprocess.Popen(
        [sys.executable, str(monitor_script)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        preexec_fn=os.setpgrp,  # separa il gruppo di processo
    )

    # Salva il PID per riconoscerlo in futuro
    MONITOR_FLAG.write_text(str(process.pid))
    return True


def notify_monitor(dag_id: str, execution_id: str):
    """
    Invia i nuovi parametri al monitor attivo tramite file condiviso.
    """
    msg = f"{dag_id}:{execution_id}\n"
    with MONITOR_INPUT.open("a") as f:
        f.write(msg)
