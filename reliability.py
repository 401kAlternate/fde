"""Bounded retry and deterministic fallback for optional AI suggestions."""
import logging,time
from urllib.error import HTTPError,URLError
from triage import classify,CATEGORIES
from ai_classifier import classify_ai
log=logging.getLogger("fde.reliability")
def suggest(message,provider=classify_ai,sleep=time.sleep):
    baseline,reason=classify(message)
    start=time.monotonic()
    for attempt in range(1,3):
        try:
            category=provider(message)
            if category not in CATEGORIES: raise ValueError("Invalid category")
            log.info("suggestion source=ai attempts=%d latency_ms=%.1f",attempt,(time.monotonic()-start)*1000)
            return {"category":category,"source":"ai","attempts":attempt,"requires_review":True}
        except (HTTPError,URLError,TimeoutError) as exc:
            retryable=not isinstance(exc,HTTPError) or exc.code in (429,500,502,503,504)
            if retryable and attempt==1:
                sleep(1);continue
            break
        except Exception:
            break
    log.warning("suggestion source=rules attempts=%d latency_ms=%.1f",attempt,(time.monotonic()-start)*1000)
    return {"category":baseline,"source":"rules","attempts":attempt,"requires_review":True,"reason":reason}
