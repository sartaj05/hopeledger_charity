from urllib.parse import parse_qs, urlparse


SIGNED_URL_QUERY_KEYS = {
    "X-Amz-Signature",
    "Signature",
}


def private_storage_failures(storage, key):
    """Return safe, non-secret failures for the private media contract."""
    failures = []
    backend_name = f"{storage.__class__.__module__}.{storage.__class__.__name__}"
    if "storages.backends.s3" not in backend_name:
        failures.append("storage backend must be django-storages S3")

    if not getattr(storage, "querystring_auth", False):
        failures.append("storage query-string authentication is disabled")

    try:
        signed_url = storage.url(key)
    except Exception as error:
        failures.append(f"storage signed URL unavailable ({error.__class__.__name__})")
        return failures

    parsed_url = urlparse(str(signed_url))
    if parsed_url.scheme != "https":
        failures.append("storage signed URL must use HTTPS")
    if not (parse_qs(parsed_url.query).keys() & SIGNED_URL_QUERY_KEYS):
        failures.append("storage URL is not signed")
    return failures
