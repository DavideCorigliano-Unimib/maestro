#!/usr/bin/env python3
import time
import sqlite3
import argparse
from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.text import Text
from pathlib import Path
import time

INPUT_FILE = Path("/tmp/maestro_monitor_input.txt")


def get_outputs(dag_id: str, execution_id: str, db_path="maestro.db"):
    """
    Legge tutti i record della tabella outputs per la DAG ed execution date.
    Restituisce una lista di dizionari.
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, task_id, task_type, dag_id, execution_id, output, timestamp
        FROM outputs
        WHERE dag_id = ? AND execution_id = ?
        ORDER BY timestamp ASC
        """,
        (dag_id, execution_id),
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def build_table(rows):
    """
    Crea una tabella Rich per visualizzare i risultati nel formato desiderato.
    Colonne: id, timestamp, dag_id, task_id, task_type, output
    """

    table = Table(show_header=True, header_style="bold magenta")

    table.add_column("id", style="dim", width=36)
    table.add_column("timestamp", style="cyan", width=26)
    table.add_column("dag_id", style="green", width=20)
    table.add_column("task_id", style="yellow", width=10)
    table.add_column("task_type", style="bright_blue", width=12)
    table.add_column("output", style="white", overflow="fold")

    for row in rows:
        table.add_row(
            row.get("id", ""),
            row.get("timestamp", ""),
            row.get("dag_id", ""),
            row.get("task_id", ""),
            row.get("task_type", ""),
            row.get("output", ""),
        )

    # Aggiungiamo un piccolo spazio e un messaggio di chiusura
    table.add_section()
    table.add_row(
        Text("💡 Press Ctrl+C to dismiss this console.", style="dim"),
        "", "", "", "", "",
    )

    return table


def main():
    parser = argparse.ArgumentParser(description="Monitor live outputs from maestro.db")
    parser.add_argument("--dag", required=True, help="DAG ID to monitor")
    parser.add_argument("--execution", required=True, help="Execution ID to monitor")
    parser.add_argument("--db", default="maestro.db", help="Path to maestro database")
    args = parser.parse_args()

    console = Console()

    console.rule(f"[bold cyan]📡 Live Outputs (DAG: {args.dag})[/bold cyan]")

    with Live(refresh_per_second=2, console=console, transient=False) as live:

        # Leggiamo dinamicamente i DAG da monitorare
        if INPUT_FILE.exists():
            with INPUT_FILE.open("r+") as f:
                lines = f.readlines()
                f.truncate(0)
            for line in lines:
                parts = line.strip().split(":")
                if len(parts) == 2:
                    dag_id, execution_id = parts
                    if dag_id not in monitored_dags:
                        console.print(f"\n🆕 New DAG detected: [bold cyan]{dag_id}[/] ({execution_id})")
                        monitored_dags[dag_id] = execution_id

        last_count = 0


        while True:
            all_rows = []

            # 🔄 Legge dinamicamente i nuovi DAG da monitorare (file condiviso)
            if INPUT_FILE.exists():
                with INPUT_FILE.open("r+") as f:
                    lines = f.readlines()
                    f.truncate(0)
                for line in lines:
                    parts = line.strip().split(":")
                    if len(parts) == 2:
                        new_dag, new_exec = parts
                        if new_dag not in monitored_dags:
                            console.print(f"\n🆕 New DAG detected: [bold cyan]{new_dag}[/] ({new_exec})")
                            monitored_dags[new_dag] = new_exec

            # 🔁 Ora interroga il DB per tutti i DAG monitorati
            for dag_id, execution_id in monitored_dags.items():
                rows = fetch_outputs(dag_id, execution_id)
                all_rows.extend(rows)

            # 🔧 Mostra tutti gli output insieme nella tabella
            table = build_table(all_rows)
            live.update(table)

            time.sleep(2)


if __name__ == "__main__":
    main()
