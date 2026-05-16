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
from rest_framework import generics, permissions, status  
    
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