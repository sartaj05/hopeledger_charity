from django.db.models import Q
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.models import Notification
from apps.notifications.serializers import NotificationSerializer
from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log


class NotificationListAPIView(generics.ListAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Notification.objects.filter(
            recipient=self.request.user
        ).order_by("-created_at")

        search = self.request.query_params.get("search", "").strip()
        is_read = self.request.query_params.get("is_read", "").strip()
        limit = self.request.query_params.get("limit", "").strip()

        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(message__icontains=search)
                | Q(notification_type__icontains=search)
                | Q(target_model__icontains=search)
            )

        if is_read == "true":
            queryset = queryset.filter(is_read=True)

        elif is_read == "false":
            queryset = queryset.filter(is_read=False)

        if limit:
            try:
                limit_value = int(limit)
                queryset = queryset[:limit_value]
            except ValueError:
                pass

        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        serializer = self.get_serializer(queryset, many=True)

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.NOTIFICATION_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Notification",
            target_display="Notification center",
            message="Notification list was viewed.",
            metadata={
                "result_count": queryset.count(),
                "is_read": request.query_params.get("is_read", ""),
                "search_used": bool(request.query_params.get("search")),
            },
        )

        unread_count = Notification.objects.filter(
            recipient=request.user,
            is_read=False,
        ).count()

        return Response(
            {
                "message": "Notifications loaded successfully.",
                "unread_count": unread_count,
                "results": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class NotificationDetailAPIView(generics.RetrieveDestroyAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        notification = self.get_object()
        create_audit_log(
            request=request,
            target=notification,
            action_type=AuditLog.ActionType.NOTIFICATION_DETAIL_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"Notification {notification.id} was viewed.",
            metadata={"notification_id": notification.id},
        )
        return response

    def destroy(self, request, *args, **kwargs):
        notification = self.get_object()
        response = super().destroy(request, *args, **kwargs)

        create_audit_log(
            request=request,
            target_model="Notification",
            target_id=notification.id,
            target_display=notification.title,
            action_type=AuditLog.ActionType.NOTIFICATION_DELETED,
            severity=AuditLog.Severity.LOW,
            message=f"Notification {notification.id} was deleted.",
            metadata={"notification_id": notification.id, "title": notification.title},
        )

        return response


class NotificationMarkReadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        notification = generics.get_object_or_404(
            Notification,
            pk=pk,
            recipient=request.user,
        )

        notification.mark_as_read()

        create_audit_log(
            request=request,
            target=notification,
            action_type=AuditLog.ActionType.NOTIFICATION_READ,
            severity=AuditLog.Severity.LOW,
            message=f"Notification {notification.id} was marked as read.",
            metadata={"notification_id": notification.id},
        )

        return Response(
            {
                "message": "Notification marked as read.",
                "notification": NotificationSerializer(notification).data,
            },
            status=status.HTTP_200_OK,
        )


class NotificationMarkAllReadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        unread_notifications = Notification.objects.filter(
            recipient=request.user,
            is_read=False,
        )

        for notification in unread_notifications:
            notification.mark_as_read()

        updated_count = unread_notifications.count()
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.NOTIFICATIONS_MARKED_READ,
            severity=AuditLog.Severity.LOW,
            message=f"{updated_count} notifications were marked as read.",
            metadata={"updated_count": updated_count},
        )

        return Response(
            {
                "message": "All notifications marked as read.",
                "updated_count": updated_count,
            },
            status=status.HTTP_200_OK,
        )


class NotificationUnreadCountAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        unread_count = Notification.objects.filter(
            recipient=request.user,
            is_read=False,
        ).count()

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.NOTIFICATION_COUNT_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Notification",
            target_display="Unread notification count",
            message="Unread notification count was viewed.",
            metadata={"unread_count": unread_count},
        )

        return Response(
            {
                "unread_count": unread_count,
            },
            status=status.HTTP_200_OK,
        )
