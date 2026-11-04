from rest_framework.pagination import PageNumberPagination


class PlatformPageNumberPagination(PageNumberPagination):
    """Shared bounded pagination for list endpoints implemented with APIView."""

    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50
