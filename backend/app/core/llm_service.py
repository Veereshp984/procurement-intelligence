
import os
import time
import logging
import threading

from groq import RateLimitError

logger = logging.getLogger(__name__)

DEFAULT_MODEL = os.getenv(
    "GROQ_PRIMARY_MODEL",
    "openai/gpt-oss-20b"
)

# Global request control
_request_lock = threading.Lock()

# Minimum delay between consecutive requests
MIN_REQUEST_INTERVAL = 2.0

_last_request_time = 0.0


def _throttle_request():
    """
    Serialize requests and maintain a minimum interval
    between consecutive Groq API calls.
    """
    global _last_request_time

    with _request_lock:
        current_time = time.monotonic()

        elapsed = current_time - _last_request_time

        if elapsed < MIN_REQUEST_INTERVAL:
            wait_time = MIN_REQUEST_INTERVAL - elapsed

            logger.info(
                "Throttling LLM request for %.2f seconds",
                wait_time
            )

            time.sleep(wait_time)

        _last_request_time = time.monotonic()


def create_chat_completion(client, **kwargs):
    """
    Centralized Groq API wrapper.

    Features:
    - Centralized model selection
    - Request throttling
    - Token usage logging
    - Rate-limit detection
    - API error logging
    """

    model = kwargs.pop("model", DEFAULT_MODEL)

    logger.info(
        "LLM request started | Model: %s",
        model
    )

    _throttle_request()

    try:
        response = client.chat.completions.create(
            model=model,
            **kwargs
        )

        usage = response.usage

        if usage:
            logger.info(
                "LLM usage | Model: %s | Input: %s | Output: %s | Total: %s",
                model,
                usage.prompt_tokens,
                usage.completion_tokens,
                usage.total_tokens
            )

        logger.info(
            "LLM request completed | Model: %s",
            model
        )

        return response

    except RateLimitError as error:
        logger.error(
            "Groq rate limit exceeded | Model: %s | Error: %s",
            model,
            error
        )
        raise

    except Exception:
        logger.exception(
            "LLM request failed | Model: %s",
            model
        )
        raise
