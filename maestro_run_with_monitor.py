#!/usr/bin/env python3
import subprocess
import shlex
import sys
import shutil
import os
from maestro.server.internals.monitor_manager import start_monitor_if_needed, notify_monitor


TERMINAL_CANDIDATES = [
    # (command, args-to-run-a-command)
    ("gnome-terminal", ["--"]),
    ("x-terminal-emulator", ["-e"]),
    ("konsole", ["-e"]),
    ("xfce4-terminal", ["-e"]),
    ("lxterminal", ["-e"]),
    ("mate-terminal", ["-e"]),
    # puoi aggiungerne altri qui
]


def find_available_terminal():
    """
    Restituisce una tupla (cmd, args) del primo terminale disponibile sul sistema,
    oppure None se non ne trova nessuno.
    """
    for cmd, args in TERMINAL_CANDIDATES:
        if shutil.which(cmd):
            return cmd, args
    return None, None


def main():
    if len(sys.argv) < 2:
        print("Usage: python maestro_run_with_monitor.py <dag_file.yaml>")
        sys.exit(1)

    dag_file = sys.argv[1]

    # 🧠 Comando originale maestro
    run_cmd = f"maestro run {shlex.quote(dag_file)}"
    process = subprocess.Popen(
        shlex.split(run_cmd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    dag_id = None
    execution_id = None

    # 🔁 Leggiamo in tempo reale l'output del processo maestro
    for line in process.stdout:
        print(line, end="")

        # 📦 Estraiamo DAG ID ed Execution ID
        if "DAG ID:" in line:
            dag_id = line.strip().split(":", 1)[1].strip()
        elif "Execution ID:" in line:
            execution_id = line.strip().split(":", 1)[1].strip()

        # 🚀 Quando li abbiamo entrambi, lanciamo/aggiorniamo il monitor
        if dag_id and execution_id:
            print(f"\n🚀 Launching output monitor for DAG '{dag_id}' ({execution_id})...\n")

            try:
                # 1️⃣ Avvia il monitor se non esiste già
                started_new = start_monitor_if_needed()
                if started_new:
                    print("✅ Output monitor launched.")
                else:
                    print("🟢 Reusing existing output monitor.")

                # 2️⃣ Notifica il monitor che è partita una nuova DAG
                notify_monitor(dag_id, execution_id)
                print(f"📡 Streaming outputs for DAG '{dag_id}' ({execution_id})")

            except Exception as e:
                print(f"⚠️  Could not start or notify monitor: {e}")

            # 🔧 Non azzeriamo subito: se vuoi seguire anche DAG successive,
            # puoi lasciare questi valori; altrimenti, azzerali per singolo run
            dag_id = None
            execution_id = None

    process.wait()
    print("\n✅ Maestro run finished.")


if __name__ == "__main__":
    main()
