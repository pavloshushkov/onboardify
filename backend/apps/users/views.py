from rest_framework import generics, permissions
from rest_framework.response import Response

from .serializers import UserMeSerializer, UserRegistrationSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                "id": user.id,
                "email": user.email,
                "status": user.status,
            },
            status=201,
        )


class MeView(generics.RetrieveAPIView):
    serializer_class = UserMeSerializer

    def get_object(self):
        return self.request.user
