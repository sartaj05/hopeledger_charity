def get_client_ip(request):
    """
    Get client IP address from request.
    Works behind proxy also, using X-Forwarded-For first.
    """

    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")

    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()

    return request.META.get("REMOTE_ADDR")