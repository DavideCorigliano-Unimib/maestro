#!/usr/bin/env python3
import sqlite3
import time
import argparse
from datetime import datetime
from rich.console import Console
from rich.table import Table

DB_PATH = "maestro.db"
REFRESH_INTERVAL = 1.0  # secondi

def fetch_outputs(conn, dag_id=None, execution_id=None, last_seen=None):
    cursor = conn.cursor()
    query = "SELECT id, task_id, task_type, dag_id, execution_id, output, timestamp FROM outputs"
    params = []

    filters = []
    if dag_id:
        filters.append("dag_id = ?")
        params.append(dag_id)
    if execution_id:
        filters.append("execution_id = ?")
        params.append(execution_id)
    if last_seen:
        filters.append("timestamp > ?")
        params.append(last_seen)

    if filters:
        query += " WHERE " + " AND ".join(filters)

    query += " ORDER BY timestamp ASC"
    cursor.execute(query, params)
    return cursor.fetchall()

def main():
    parser = argparse.ArgumentParser(description="Monitor live outputs from Maestro DAGs.")
    parser.add_argument("--dag", help="Filter by DAG ID", required=False)
    parser.add_argument("--execution", help="Filter by Execution ID", required=False)
    args = parser.parse_args()

    console = Console()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    console.print(f"[bold cyan]🔍 Monitoring outputs from DAG[/] [yellow]{args.dag or 'ALL'}[/] "
                  f"(execution: [green]{args.execution or 'ALL'}[/])")
    console.rule("[bold]Live Outputs[/bold]")

    last_seen = None
    seen_ids = set()

    try:
        while True:
            rows = fetch_outputs(conn, args.dag, args.execution, last_seen)
            for row in rows:
                if row["id"] in seen_ids:
                    continue
                seen_ids.add(row["id"])
                ts = datetime.fromisoformat(row["timestamp"]) if row["timestamp"] else None
                console.print(f"[dim]{ts.strftime('%H:%M:%S')}[/dim] "
                              f"[bold]{row['task_type']}[/bold] ({row['task_id']}): {row['output']}")
                last_seen = row["timestamp"]
            time.sleep(REFRESH_INTERVAL)
    except KeyboardInterrupt:
        console.print("\n[bold red]Monitoring stopped by user.[/bold]")
    finally:
        conn.close()

if __name__ == "__main__":
    main()
