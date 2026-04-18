"""
Models - App Accounts (Utilizadores)
Modelo de utilizador personalizado para o Bewitaa
"""
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    """Manager personalizado para o modelo User."""

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('O email é obrigatório.')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Modelo de utilizador personalizado.
    Usa email como identificador principal em vez do username.
    """
    email       = models.EmailField(unique=True, verbose_name='Email')
    first_name  = models.CharField(max_length=100, verbose_name='Primeiro nome')
    last_name   = models.CharField(max_length=100, verbose_name='Último nome')
    phone       = models.CharField(max_length=20, blank=True, verbose_name='Telefone')
    is_active   = models.BooleanField(default=True, verbose_name='Ativo')
    is_staff    = models.BooleanField(default=False, verbose_name='Staff')
    date_joined = models.DateTimeField(default=timezone.now, verbose_name='Data de registo')

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    class Meta:
        verbose_name = 'Utilizador'
        verbose_name_plural = 'Utilizadores'
        ordering = ['-date_joined']

    def __str__(self):
        return f'{self.get_full_name()} <{self.email}>'

    def get_full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()


class Address(models.Model):
    """Endereço de entrega do utilizador."""

    class AddressType(models.TextChoices):
        BILLING  = 'billing',  'Faturação'
        SHIPPING = 'shipping', 'Entrega'

    user         = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    address_type = models.CharField(max_length=10, choices=AddressType.choices, default=AddressType.SHIPPING)
    street       = models.CharField(max_length=255, verbose_name='Rua')
    number       = models.CharField(max_length=20, verbose_name='Número')
    complement   = models.CharField(max_length=100, blank=True, verbose_name='Complemento')
    neighborhood = models.CharField(max_length=100, verbose_name='Bairro')
    city         = models.CharField(max_length=100, verbose_name='Cidade')
    province     = models.CharField(max_length=100, verbose_name='Província')
    postal_code  = models.CharField(max_length=20, verbose_name='Código Postal')
    country      = models.CharField(max_length=100, default='Angola', verbose_name='País')
    is_default   = models.BooleanField(default=False, verbose_name='Endereço padrão')
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Endereço'
        verbose_name_plural = 'Endereços'

    def __str__(self):
        return f'{self.street}, {self.number} - {self.city}'

    def save(self, *args, **kwargs):
        # Garante apenas um endereço padrão por utilizador e tipo
        if self.is_default:
            Address.objects.filter(
                user=self.user,
                address_type=self.address_type,
                is_default=True
            ).update(is_default=False)
        super().save(*args, **kwargs)
