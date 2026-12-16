from django.conf import settings
from django.conf.urls.static import static
from django.db import connection
from django.db.utils import OperationalError
from django.core.files.storage import default_storage
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
@extend_schema(responses=OpenApiTypes.OBJECT)
def health_check(request):
    database_status = "ok"
    storage_status = "ok"

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except OperationalError:
        database_status = "unavailable"

    try:
        default_storage.exists(settings.STORAGE_HEALTHCHECK_KEY)
    except Exception:
        storage_status = "unavailable"

    if database_status != "ok" or storage_status != "ok":
        return Response(
            {
                "status": "degraded",
                "database": database_status,
                "storage": storage_status,
            },
            status=503,
        )

    return Response(
        {
            "status": "ok",
            "database": database_status,
            "storage": storage_status,
        }
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def api_v1_contract(request):
    return Response(
        {
            "version": "v1",
            "status": "stable",
            "base_path": "/api/v1/",
            "contract": "Versioned API routes are backward-compatible aliases of the stable v1 contract.",
        }
    )


api_v1_urlpatterns = [
    path("", api_v1_contract, name="api_v1_contract"),
    path("health/", health_check, name="health_check_v1"),
    path("accounts/", include(("apps.accounts.urls", "accounts_v1"), namespace="accounts_v1")),
    path("charities/", include(("apps.charities.urls", "charities_v1"), namespace="charities_v1")),
    path("help-requests/", include(("apps.help_requests.urls", "help_requests_v1"), namespace="help_requests_v1")),
    path("donations/", include(("apps.donations.urls", "donations_v1"), namespace="donations_v1")),
    path("dashboard/", include(("apps.dashboard.urls", "dashboard_v1"), namespace="dashboard_v1")),
    path("audit/", include(("apps.audit.urls", "audit_v1"), namespace="audit_v1")),
    path("notifications/", include(("apps.notifications.urls", "notifications_v1"), namespace="notifications_v1")),
    path("fraud/", include(("apps.fraud.urls", "fraud_v1"), namespace="fraud_v1")),
    path("support/", include(("apps.business_support.urls", "support_v1"), namespace="support_v1")),
    path("chatbot/", include(("apps.chatbot.urls", "chatbot_v1"), namespace="chatbot_v1")),
]


urlpatterns = [
    path("api/health/", health_check, name="health_check"),

    path("api/accounts/", include("apps.accounts.urls")),
    path("api/charities/", include("apps.charities.urls")),
    path("api/help-requests/", include("apps.help_requests.urls")),
    path("api/donations/", include("apps.donations.urls")),
    path("api/dashboard/", include("apps.dashboard.urls")),
    path("api/audit/", include("apps.audit.urls")),
    path("api/notifications/", include("apps.notifications.urls")),
    path("api/fraud/", include("apps.fraud.urls")),
    path("api/support/", include("apps.business_support.urls")),
    path("api/chatbot/", include("apps.chatbot.urls")),
    path("api/v1/", include((api_v1_urlpatterns, "api_v1"), namespace="api_v1")),
]


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += [
        path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
        path(
            "api/docs/",
            SpectacularSwaggerView.as_view(url_name="schema"),
            name="swagger-ui",
        ),
    ]
