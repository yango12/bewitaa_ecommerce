"""
Views - App Accounts
Endpoints de autenticação e gestão de utilizadores
"""
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema, extend_schema_view

from .serializers import (
    CustomTokenObtainPairSerializer,
    RegisterSerializer,
    UserSerializer,
    ChangePasswordSerializer,
    AddressSerializer,
)
from .models import Address

User = get_user_model()


@extend_schema(tags=['Auth'])
class LoginView(TokenObtainPairView):
    """
    Endpoint de login. Retorna access e refresh tokens JWT.
    O access token expira em 60 minutos.
    """
    serializer_class = CustomTokenObtainPairSerializer


@extend_schema(tags=['Auth'])
class RegisterView(generics.CreateAPIView):
    """Registo de novo utilizador na plataforma Bewitaa."""
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Gera tokens automaticamente após registo
        refresh = RefreshToken.for_user(user)
        return Response({
            'message': 'Conta criada com sucesso!',
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access':  str(refresh.access_token),
            }
        }, status=status.HTTP_201_CREATED)


@extend_schema(tags=['Auth'])
class LogoutView(generics.GenericAPIView):
    """Invalida o refresh token (logout)."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data['refresh']
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({'message': 'Sessão encerrada com sucesso.'}, status=status.HTTP_200_OK)
        except Exception:
            return Response({'error': 'Token inválido ou expirado.'}, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(tags=['Users'])
class ProfileView(generics.RetrieveUpdateAPIView):
    """Perfil do utilizador autenticado."""
    serializer_class  = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


@extend_schema(tags=['Users'])
class ChangePasswordView(generics.UpdateAPIView):
    """Alteração de senha do utilizador autenticado."""
    serializer_class  = ChangePasswordSerializer
    permission_classes = [IsAuthenticated]

    def update(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        return Response({'message': 'Senha alterada com sucesso.'})


@extend_schema(tags=['Users'])
class AddressViewSet(viewsets.ModelViewSet):
    """CRUD completo de endereços do utilizador."""
    serializer_class  = AddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

    @extend_schema(summary='Definir endereço como padrão')
    @action(detail=True, methods=['post'])
    def set_default(self, request, pk=None):
        address = self.get_object()
        Address.objects.filter(
            user=request.user, address_type=address.address_type
        ).update(is_default=False)
        address.is_default = True
        address.save()
        return Response({'message': 'Endereço padrão definido.'})
