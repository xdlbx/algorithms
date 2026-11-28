"""One entry point for private release changes after the initial migration."""
import json

from reconcile import QUEUE, main


if __name__ == "__main__":
    if json.loads(QUEUE.read_text()).get("reconcile") is not True:
        raise ValueError("publication must extend a verified receipt with an explicit reconciliation queue")
    main()
