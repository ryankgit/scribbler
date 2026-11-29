from typing import Any

def pick(cli: Any | None, configured: Any) -> Any:
    return cli if cli is not None else configured
