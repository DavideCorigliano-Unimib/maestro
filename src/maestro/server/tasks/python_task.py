import io
import uuid
import logging
from datetime import datetime
from contextlib import redirect_stdout
from typing import Optional

from pydantic import Field

from maestro.server.tasks.base import BaseTask
from maestro.server.internals.status_manager import StatusManager
from maestro.server.internals.models import OutputORM


class PythonTask(BaseTask):
    """
    Executes a Python snippet provided as a string or a file path.
    """
    code: Optional[str] = Field(default=None, description="Inline Python code to execute")
    script_path: Optional[str] = Field(default=None, description="Path to a .py file to execute")

    def execute_local(self):
        logger = logging.getLogger(__name__)

        # 1️⃣ prepariamo un buffer per catturare tutto ciò che viene stampato
        buffer = io.StringIO()

        try:
            # 2️⃣ reindirizziamo stdout dentro il buffer
            with redirect_stdout(buffer):
                # 3️⃣ decidiamo cosa eseguire
                if self.code:
                    exec(self.code, {})
                elif self.script_path:
                    with open(self.script_path, "r") as f:
                        code = f.read()
                    exec(code, {})
                else:
                    raise ValueError("PythonTask requires either 'code' or 'script_path'.")

            # 4️⃣ recuperiamo tutto ciò che è stato stampato
            output_text = buffer.getvalue().strip()

            # 5️⃣ logghiamo comunque qualcosa
            if output_text:
                logger.info(f"[PythonTask output]\n{output_text}")
            else:
                logger.info("[PythonTask] No output produced")

            # 6️⃣ salviamo nella tabella outputs
            try:
                logger.debug(f"--- DEBUG: dag_id={getattr(self, 'dag_id', None)} | execution_id={getattr(self, 'execution_id', None)} ---")

                with StatusManager("maestro.db") as sm:
                    new_output = OutputORM(
                        id=str(uuid.uuid4()),
                        task_id=self.task_id,
                        task_type=self.__class__.__name__,
                        output=output_text or "(no output)",
                        timestamp=datetime.now(),
                        dag_id=self.dag_id,              # 👈 nuovo campo
                        execution_id=self.execution_id,  # 👈 nuovo campo
                    )
                    sm.session.add(new_output)
                    sm.session.commit()
            except Exception as db_err:
                logger.warning(f"[PythonTask] Could not save output: {db_err}")

        finally:
            buffer.close()
