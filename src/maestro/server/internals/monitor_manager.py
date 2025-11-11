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
            pass  # PID corrotto, ignora

    # 🔹 2️⃣ Costruisce il path assoluto di output_monitor.py nella root del progetto
    # monitor_manager.py → src/maestro/server/internals/monitor_manager.py
    # saliamo di 4 livelli: internals → server → maestro → src → root
    monitor_script = Path(__file__).resolve().parents[4] / "output_monitor.py"

    if not monitor_script.exists():
        print(f"❌ ERRORE: impossibile trovare output_monitor.py in {monitor_script}")
        print("Suggerimento: assicurati che il file esista nella root del progetto Maestro.")
        return False

    # 🔹 3️⃣ Trova un terminale disponibile
    terminal_cmd = shutil.which("x-terminal-emulator") or shutil.which("gnome-terminal")

    # 🔹 4️⃣ Avvia il terminale in modo che rimanga aperto
    if terminal_cmd:
        process = subprocess.Popen([
            terminal_cmd, "-e",

            # Vecchia versione con i glitch
            # f"bash -c 'python3 {monitor_script}; echo \"\\n[Press Ctrl+C to close]\"; exec bash'"

            f"bash -c 'python3 {monitor_script}'"

        ])
    else:
        # fallback: esegui nel terminale corrente
        process = subprocess.Popen(
            [sys.executable, str(monitor_script)],
            preexec_fn=os.setpgrp,
        )

    # 🔹 5️⃣ Scrivi il PID
    MONITOR_FLAG.write_text(str(process.pid))
    return True


def notify_monitor(dag_id: str, execution_id: str):
    """
    Invia i nuovi parametri al monitor attivo tramite file condiviso.
    """
    msg = f"{dag_id}:{execution_id}\n"
    with MONITOR_INPUT.open("a") as f:
        f.write(msg)
