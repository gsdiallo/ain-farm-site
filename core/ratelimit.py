import hashlib

from django.core.cache import cache


def client_key(request, scope):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    address = forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR", "inconnu")
    digest = hashlib.sha256(f"{scope}:{address}".encode("utf-8")).hexdigest()[:24]
    return f"rate:{scope}:{digest}"


def rate_limited(request, scope, limit=5, window=600):
    """Retourne True si le quota est dépassé. Cache local ; utiliser Redis en multi-instances."""
    key = client_key(request, scope)
    if cache.add(key, 1, timeout=window):
        return False
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=window)
        return False
    return count > limit


def rate_clear(request, scope):
    cache.delete(client_key(request, scope))
