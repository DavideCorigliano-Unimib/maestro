import time
import logging
from typing import Optional
from datetime import datetime
import uuid

from rich import get_console

from maestro.server.tasks.base import BaseTask
from maestro.server.internals.status_manager import StatusManager
from maestro.server.internals.models import OutputORM


class PrintTask(BaseTask):
    """A task that prints a message to the console."""
    message: str
    delay: Optional[int] = 0

    def execute_local(self):
        logger = logging.getLogger(__name__)
        console = get_console()

        # 1️⃣ Messaggio di output
        output_text = f"[PrintTask] {self.message}"

        # 2️⃣ Mostra in console e nei log
        console.print(output_text)
        logger.info(output_text)

        # 3️⃣ Eventuale delay
        if self.delay:
            time.sleep(self.delay)

        logger.debug(f"--- DEBUG: dag_id={getattr(self, 'dag_id', None)} | execution_id={getattr(self, 'execution_id', None)} ---")


        # 4️⃣ Salvataggio nel database outputs
        try:
            with StatusManager("maestro.db") as sm:
                new_output = OutputORM(
                    id=str(uuid.uuid4()),
                    task_id=self.task_id,
                    task_type=self.__class__.__name__,
                    output=output_text,
                    timestamp=datetime.now(),
                    dag_id=self.dag_id,              # 👈 nuovo campo
                    execution_id=self.execution_id,  # 👈 nuovo campo
                )
                sm.session.add(new_output)
                sm.session.commit()
        except Exception as e:
            logger.warning(f"Could not save output for {self.task_id}: {e}")
