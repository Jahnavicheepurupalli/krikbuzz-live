import httpx
from groq import Groq


def get_groq_client(api_key: str, timeout: float = 10.0) -> Groq:
    """
    Create a Groq client compatible with httpx >= 0.28.
    groq==0.9.0 passes deprecated `proxies=` into httpx.Client unless we supply
    our own `http_client` instance explicitly.
    """
    # max_retries=0 prevents the SDK from burning extra requests/delays on HTTP 429 daily limits
    http_client = httpx.Client(timeout=timeout)
    return Groq(api_key=api_key, http_client=http_client, max_retries=0)
