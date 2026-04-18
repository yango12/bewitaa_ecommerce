"""
Models - App Orders
Gestão de encomendas do e-commerce Bewitaa
"""
import uuid
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


def generate_order_number():
    """Gera número de encomenda único: BWT-XXXXXX."""
    return f"BWT-{uuid.uuid4().hex[:8].upper()}"


class Order(models.Model):
    """Encomenda realizada pelo utilizador."""

    class Status(models.TextChoices):
        PENDING    = 'pending',    'Pendente'
        CONFIRMED  = 'confirmed',  'Confirmada'
        PROCESSING = 'processing', 'Em processamento'
        SHIPPED    = 'shipped',    'Enviada'
        DELIVERED  = 'delivered',  'Entregue'
        CANCELLED  = 'cancelled',  'Cancelada'
        REFUNDED   = 'refunded',   'Reembolsada'

    class PaymentStatus(models.TextChoices):
        PENDING  = 'pending',  'Pendente'
        PAID     = 'paid',     'Pago'
        FAILED   = 'failed',   'Falhado'
        REFUNDED = 'refunded', 'Reembolsado'

    order_number   = models.CharField(max_length=20, unique=True, default=generate_order_number)
    user           = models.ForeignKey(User, on_delete=models.PROTECT, related_name='orders')
    status         = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    payment_status = models.CharField(max_length=10, choices=PaymentStatus.choices, default=PaymentStatus.PENDING)

    # Endereço de entrega (snapshot no momento da compra)
    shipping_name    = models.CharField(max_length=200)
    shipping_email   = models.EmailField()
    shipping_phone   = models.CharField(max_length=20, blank=True)
    shipping_street  = models.CharField(max_length=255)
    shipping_number  = models.CharField(max_length=20)
    shipping_city    = models.CharField(max_length=100)
    shipping_province = models.CharField(max_length=100)
    shipping_postal_code = models.CharField(max_length=20)
    shipping_country = models.CharField(max_length=100, default='Angola')

    # Valores
    subtotal       = models.DecimalField(max_digits=10, decimal_places=2)
    shipping_cost  = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    discount       = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    total          = models.DecimalField(max_digits=10, decimal_places=2)

    # Rastreamento
    tracking_code  = models.CharField(max_length=100, blank=True)
    notes          = models.TextField(blank=True, verbose_name='Notas do pedido')

    created_at     = models.DateTimeField(auto_now_add=True)
    updated_at     = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name        = 'Encomenda'
        verbose_name_plural = 'Encomendas'
        ordering            = ['-created_at']

    def __str__(self):
        return f'Encomenda {self.order_number} - {self.user.get_full_name()}'


class OrderItem(models.Model):
    """Item de uma encomenda (snapshot do produto na compra)."""
    order       = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product     = models.ForeignKey('products.Product', on_delete=models.PROTECT)
    product_name  = models.CharField(max_length=255)  # snapshot
    product_sku   = models.CharField(max_length=100)   # snapshot
    variant_info  = models.CharField(max_length=200, blank=True)
    quantity      = models.PositiveIntegerField()
    unit_price    = models.DecimalField(max_digits=10, decimal_places=2)
    total_price   = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f'{self.quantity}x {self.product_name}'

    def save(self, *args, **kwargs):
        self.total_price = self.unit_price * self.quantity
        super().save(*args, **kwargs)


class OrderStatusHistory(models.Model):
    """Histórico de mudanças de estado da encomenda."""
    order      = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='status_history')
    old_status = models.CharField(max_length=15)
    new_status = models.CharField(max_length=15)
    note       = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
