import queue
import threading
from typing import Any, Callable


class SessionWorker:
    def __init__(self, session_factory: Callable[[], Any]):
        self._in = queue.Queue()
        self._t = threading.Thread(target=self._run, args=(session_factory,), name="SessionWorkerThread")
        self._t.start()
        
    def _run(self, session_factory: Callable[[], Any]):
        session = session_factory()
        while True:
            func, result_queue = self._in.get()
            if func is None:
                break
            try:
                result = func(session)
                result_queue.put((True, result))
            except Exception as e:
                result_queue.put((False, e))
                
    def submit(self, func: Callable[[Any], Any]) -> Any:
        outq: queue.Queue() = queue.Queue()
        self._in.put((func, outq))
        success, result = outq.get()
        if success:
            return result
        else:
            raise result