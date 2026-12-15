from fastapi import Request
from slowapi import Limiter


def get_client_ip(request: Request) -> str:
    """Resolve the visitor IP, including proxy headers used on Vercel."""
    for header in ("x-forwarded-for", "x-real-ip"):
        value = request.headers.get(header)
        if value:
            return value.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


limiter = Limiter(key_func=get_client_ip)
