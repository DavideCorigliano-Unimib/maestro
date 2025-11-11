#!/usr/bin/env python3
import sys
import time
import sqlite3
import signal
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.text import Text

# Percorsi principali
DB_PATH = "maestro.db"
INPUT_FILE = Path("/tmp/maestro_monitor_input.txt")

console = Console()
resize_flag = False  # usato per intercettare il resize


# ───────────────────────────────────────────────────────────────
#  Gestione resize finestra (SIGWINCH)
# ───────────────────────────────────────────────────────────────
def handle_resize(signum, frame):
    """Segnala che la finestra è stata ridimensionata."""
    global resize_flag
    resize_flag = True


# Registra il gestore del segnale
signal.signal(signal.SIGWINCH, handle_resize)


def fetch_outputs(dag_id=None, execution_id=None):
    """Legge gli output dal DB per la DAG e execution specificate."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    query = "SELECT id, timestamp, dag_id, task_id, task_type, output FROM outputs"
    params = []
    if dag_id and execution_id:
        query += " WHERE dag_id = ? AND execution_id = ?"
        params = [dag_id, execution_id]
    query += " ORDER BY timestamp ASC"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return rows


def build_table(all_rows):
    """Crea la tabella Rich con le colonne ordinate."""
    table = Table(show_header=True, header_style="bold magenta")

    table.add_column("id", style="dim", width=36)
    table.add_column("timestamp", style="cyan", width=26)
    table.add_column("dag_id", style="green", width=20)
    table.add_column("task_id", style="yellow", width=12)
    table.add_column("task_type", style="bright_blue", width=14)
    table.add_column("output", style="white", overflow="fold")

    for row in all_rows:
        id, timestamp, dag_id, task_id, task_type, output = row
        table.add_row(str(id), str(timestamp), dag_id, task_id, task_type, output)

    return table


def wait_for_new_dags(monitored_dags):
    """Controlla il file condiviso per nuovi DAG da monitorare."""
    if INPUT_FILE.exists():
        lines = INPUT_FILE.read_text().strip().splitlines()
        if lines:
            INPUT_FILE.write_text("")  # svuota il file per non duplicare
            for line in lines:
                if ":" in line:
                    dag_id, execution_id = line.strip().split(":", 1)
                    if dag_id not in monitored_dags:
                        monitored_dags[dag_id] = execution_id
    return monitored_dags


def main():
    console.clear()
    console.rule("[bold cyan]📡 Maestro Live Output Monitor[/bold cyan]")

    monitored_dags = {}

    try:
        # screen=False evita flicker; transient=False mantiene lo schermo stabile
        with Live(refresh_per_second=2, console=console, screen=False, transient=False) as live:
            global resize_flag
            while True:
                # Se la finestra è stata ridimensionata, pulisci e ridisegna
                if resize_flag:
                    console.clear()
                    resize_flag = False

                monitored_dags = wait_for_new_dags(monitored_dags)
                all_rows = []
                for dag_id, execution_id in monitored_dags.items():
                    rows = fetch_outputs(dag_id, execution_id)
                    all_rows.extend(rows)

                if all_rows:
                    table = build_table(all_rows)
                    live.update(table)
                else:
                    live.update(Text("⏳ Waiting for DAG outputs...", style="dim"))

                time.sleep(2)

    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
