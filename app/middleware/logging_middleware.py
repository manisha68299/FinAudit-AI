import logging
import time

logging.basicConfig(level=logging.INFO)


async def log_requests(request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    logging.info("%s %s %s %.2fs", request.method, request.url.path,
                 response.status_code, time.perf_counter() - start)
    return response
