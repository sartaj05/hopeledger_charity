from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User
from .serializers import LoginSerializer, RegisterSerializer, UserProfileSerializer


def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)

    refresh["email"] = user.email
    refresh["role"] = user.role
    refresh["username"] = user.username

    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


class RegisterAPIView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.save()

        if user.role == User.UserRole.CHARITY:
            return Response(
                {
                    "message": "Charity registration submitted successfully. Please wait for SuperAdmin approval.",
                    "requires_approval": True,
                    "status": "PENDING",
                    "charity_registration_number": user.charity_registration_number,
                    "user": UserProfileSerializer(user).data,
                },
                status=status.HTTP_201_CREATED,
            )

        tokens = get_tokens_for_user(user)

        return Response(
            {
                "message": "Registration successful.",
                "requires_approval": False,
                "user": UserProfileSerializer(user).data,
                "tokens": tokens,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginAPIView(generics.GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        tokens = get_tokens_for_user(user)

        return Response(
            {
                "message": "Login successful.",
                "user": UserProfileSerializer(user).data,
                "tokens": tokens,
            },
            status=status.HTTP_200_OK,
        )


class ProfileAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class CharityRegistrationTrackAPIView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, registration_number, *args, **kwargs):
        user = User.objects.filter(
            role=User.UserRole.CHARITY,
            charity_registration_number__iexact=registration_number,
        ).first()

        if not user:
            return Response(
                {
                    "message": "Charity registration number not found.",
                    "found": False,
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        if user.is_verified and user.is_active:
            approval_status = "APPROVED"
            message = "Your charity account is approved. You can login now."
            can_login = True
        else:
            approval_status = "PENDING"
            message = "Your charity account is not approved by SuperAdmin yet."
            can_login = False

        return Response(
            {
                "message": message,
                "found": True,
                "registration_number": user.charity_registration_number,
                "username": user.username,
                "email": user.email,
                "approval_status": approval_status,
                "is_verified": user.is_verified,
                "is_active": user.is_active,
                "can_login": can_login,
                "created_at": user.created_at,
            },
            status=status.HTTP_200_OK,
        )
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView

from apps.common.permissions import IsSuperAdmin      
        
class PendingCharityAccountsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        pending_users = User.objects.filter(
            role=User.UserRole.CHARITY,
            is_verified=False,
            is_active=False,
            is_blocked=False,
        ).order_by("-created_at")

        data = []

        for user in pending_users:
            data.append(
                {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "phone_number": user.phone_number,
                    "role": user.role,
                    "charity_registration_number": user.charity_registration_number,
                    "is_verified": user.is_verified,
                    "is_active": user.is_active,
                    "is_blocked": user.is_blocked,
                    "created_at": user.created_at,
                    "status": "PENDING",
                }
            )

        return Response(
            {
                "message": "Pending charity accounts loaded successfully.",
                "results": data,
            },
            status=status.HTTP_200_OK,
        )
from django.utils import timezone
class ApproveCharityAccountAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, user_id):
        from apps.charities.models import CharityOrganization

        user = get_object_or_404(
            User,
            id=user_id,
            role=User.UserRole.CHARITY,
        )

        if user.is_blocked:
            return Response(
                {
                    "message": "This charity account is blocked and cannot be approved.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        charity = CharityOrganization.objects.filter(user=user).first()

        if not charity:
            return Response(
                {
                    "message": "Charity organization profile not found for this account.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.is_verified = True
        user.is_active = True
        user.is_blocked = False
        user.save(
            update_fields=[
                "is_verified",
                "is_active",
                "is_blocked",
                "updated_at",
            ]
        )

        charity.verification_status = CharityOrganization.VerificationStatus.APPROVED
        charity.is_verified = True
        charity.is_blocked = False
        charity.approved_by = request.user
        charity.approved_at = timezone.now()
        charity.rejection_reason = ""
        charity.save(
            update_fields=[
                "verification_status",
                "is_verified",
                "is_blocked",
                "approved_by",
                "approved_at",
                "rejection_reason",
                "updated_at",
            ]
        )

        return Response(
            {
                "message": "Charity account and organization profile approved successfully.",
                "user": UserProfileSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView

from apps.common.permissions import IsSuperAdmin
class RejectCharityAccountAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, user_id):
        from apps.charities.models import CharityOrganization

        user = get_object_or_404(
            User,
            id=user_id,
            role=User.UserRole.CHARITY,
        )

        rejection_reason = request.data.get("rejection_reason", "").strip()

        user.is_verified = False
        user.is_active = False
        user.is_blocked = True
        user.save(
            update_fields=[
                "is_verified",
                "is_active",
                "is_blocked",
                "updated_at",
            ]
        )

        charity = CharityOrganization.objects.filter(user=user).first()

        if charity:
            charity.verification_status = CharityOrganization.VerificationStatus.REJECTED
            charity.is_verified = False
            charity.is_blocked = True
            charity.approved_by = None
            charity.approved_at = None
            charity.rejection_reason = rejection_reason or "Rejected by SuperAdmin."
            charity.save(
                update_fields=[
                    "verification_status",
                    "is_verified",
                    "is_blocked",
                    "approved_by",
                    "approved_at",
                    "rejection_reason",
                    "updated_at",
                ]
            )

        return Response(
            {
                "message": "Charity account and organization profile rejected successfully.",
            },
            status=status.HTTP_200_OK,
        )


class CharityAccountsAdminListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        pending_users = User.objects.filter(
            role=User.UserRole.CHARITY,
            is_verified=False,
            is_active=False,
            is_blocked=False,
        ).order_by("-created_at")

        approved_users = User.objects.filter(
            role=User.UserRole.CHARITY,
            is_verified=True,
            is_active=True,
            is_blocked=False,
        ).order_by("-updated_at")

        rejected_users = User.objects.filter(
            role=User.UserRole.CHARITY,
            is_blocked=True,
        ).order_by("-updated_at")

        def serialize_user(user, status_label):
            from apps.charities.models import CharityOrganization

            charity = CharityOrganization.objects.filter(user=user).first()

            return {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "phone_number": user.phone_number,
                "role": user.role,
                "charity_registration_number": user.charity_registration_number,
                "is_verified": user.is_verified,
                "is_active": user.is_active,
                "is_blocked": user.is_blocked,
                "created_at": user.created_at,
                "updated_at": user.updated_at,
                "status": status_label,

                "has_charity_profile": charity is not None,
                "charity_profile_id": charity.id if charity else None,
                "organization_name": charity.organization_name if charity else None,
                "organization_registration_number": charity.registration_number if charity else None,
                "contact_person_name": charity.contact_person_name if charity else None,
                "contact_email": charity.contact_email if charity else None,
                "contact_phone": charity.contact_phone if charity else None,
                "city": charity.city if charity else None,
                "state": charity.state if charity else None,
                "profile_status": charity.verification_status if charity else "NOT_CREATED",
            }
        return Response(
            {
                "message": "Charity account registrations loaded successfully.",
                "summary": {
                    "pending_count": pending_users.count(),
                    "approved_count": approved_users.count(),
                    "rejected_count": rejected_users.count(),
                    "total_count": (
                        pending_users.count()
                        + approved_users.count()
                        + rejected_users.count()
                    ),
                },
                "pending": [
                    serialize_user(user, "PENDING") for user in pending_users
                ],
                "approved": [
                    serialize_user(user, "APPROVED") for user in approved_users
                ],
                "rejected": [
                    serialize_user(user, "REJECTED") for user in rejected_users
                ],
            },
            status=status.HTTP_200_OK,
        )