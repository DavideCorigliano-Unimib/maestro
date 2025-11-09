#!/usr/bin/env python3
import subprocess
import shlex
import sys
import shutil
import os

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


def launch_monitor(dag_id: str, execution_id: str):
    """
    Prova ad aprire una nuova finestra di terminale e lanciare output_monitor.py
    con i parametri giusti. Se non trova nessun terminale, esegue nel processo
    corrente come fallback.
    """
    cmd, args = find_available_terminal()

    monitor_cmd = f"python3 output_monitor.py --dag {dag_id} --execution {execution_id}"

    if sys.platform.startswith("linux") or sys.platform.startswith("darwin"):
        if cmd:
            # abbiamo trovato un terminale installato
            try:
                if "--" in args:
                    # caso gnome-terminal
                    subprocess.Popen([cmd, *args, "python3", "output_monitor.py",
                                      "--dag", dag_id, "--execution", execution_id])
                else:
                    # caso -e <command>
                    full_cmd = [cmd, *args, monitor_cmd]
                    subprocess.Popen(full_cmd)
                return
            except Exception as e:
                print(f"⚠️  Impossibile aprire un terminale separato: {e}")

        # fallback: esegui nel terminale corrente
        print("⚠️  Nessun terminale grafico trovato, eseguo il monitor in questo terminale…")
        subprocess.Popen(shlex.split(monitor_cmd))

    elif sys.platform.startswith("win"):
        # versione base per Windows
        # apre un cmd che esegue il monitor
        try:
            subprocess.Popen(
                ["cmd.exe", "/k", monitor_cmd]
            )
        except Exception as e:
            print(f"⚠️  Impossibile aprire una finestra cmd: {e}")
            subprocess.Popen(shlex.split(monitor_cmd))
    else:
        # piattaforma non riconosciuta
        print("⚠️  Piattaforma non riconosciuta, eseguo il monitor nel terminale corrente…")
        subprocess.Popen(shlex.split(monitor_cmd))


def main():
    if len(sys.argv) < 2:
        print("Usage: python maestro_run_with_monitor.py <dag_file.yaml>")
        sys.exit(1)

    dag_file = sys.argv[1]

    # comando originale maestro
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

    for line in process.stdout:
        # stampiamo comunque l'output di maestro
        print(line, end="")

        # estraiamo DAG ID ed Execution ID
        if "DAG ID:" in line:
            dag_id = line.strip().split(":", 1)[1].strip()
        elif "Execution ID:" in line:
            execution_id = line.strip().split(":", 1)[1].strip()

        # quando li abbiamo entrambi, lanciamo il monitor
        if dag_id and execution_id:
            print(f"\n🚀 Launching output monitor for DAG '{dag_id}' ({execution_id})...\n")
            launch_monitor(dag_id, execution_id)
            # opzionale: se vuoi supportare una sola apertura per run, azzera
            dag_id = None
            execution_id = None

    process.wait()
    print("\n✅ Maestro run finished.")


if __name__ == "__main__":
    main()
