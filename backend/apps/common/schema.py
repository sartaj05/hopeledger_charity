from drf_spectacular.openapi import AutoSchema
from drf_spectacular.types import OpenApiTypes
from rest_framework.generics import GenericAPIView
from rest_framework.views import APIView


class PlatformAutoSchema(AutoSchema):
    """Document raw APIView JSON responses without dropping the endpoint."""

    def _get_serializer(self):
        view = self.view

        if isinstance(view, APIView) and not isinstance(view, GenericAPIView):
            if not any(
                callable(getattr(view, attribute, None))
                for attribute in ("get_serializer", "get_serializer_class")
            ) and not hasattr(view, "serializer_class"):
                return OpenApiTypes.OBJECT

        return super()._get_serializer()
