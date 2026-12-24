from slowapi import Limiter
from slowapi.util import get_remote_address

# Shared limiter instance. Defined separately from main.py so routers can
# import it without creating a circular import (main.py imports the routers).
limiter = Limiter(key_func=get_remote_address)
