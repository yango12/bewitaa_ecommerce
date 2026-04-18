"""
Serializers + Views - App Orders
"""
# ── serializers.py ───────────────────────────────────────────
from rest_framework import serializers
from .models import Order, OrderItem, OrderStatusHistory


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model  = OrderItem
        fields = ['id', 'product', 'product_name', 'product_sku', 'variant_info',
                  'quantity', 'unit_price', 'total_price']


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model  = OrderStatusHistory
        fields = ['old_status', 'new_status', 'note', 'created_at']


class OrderSerializer(serializers.ModelSerializer):
    items          = OrderItemSerializer(many=True, read_only=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model  = Order
        fields = [
            'id', 'order_number', 'status', 'status_display', 'payment_status',
            'shipping_name', 'shipping_email', 'shipping_phone',
            'shipping_street', 'shipping_number', 'shipping_city',
            'shipping_province', 'shipping_postal_code', 'shipping_country',
            'subtotal', 'shipping_cost', 'discount', 'total',
            'tracking_code', 'notes', 'items', 'status_history',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'order_number', 'subtotal', 'total', 'created_at', 'updated_at',
        ]


class CreateOrderSerializer(serializers.Serializer):
    """Criação de encomenda a partir do carrinho."""
    address_id = serializers.IntegerField(required=True, help_text='ID do endereço de entrega')
    notes      = serializers.CharField(required=False, allow_blank=True)


# ── views.py ─────────────────────────────────────────────────
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from drf_spectacular.utils import extend_schema
from django.db import transaction

from apps.accounts.models import Address
from apps.cart.cart import Cart, CartItem


class OrderViewSet(viewsets.ModelViewSet):
    """Gestão de encomendas do utilizador."""
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Order.objects.all().prefetch_related('items', 'status_history')
        return Order.objects.filter(user=user).prefetch_related('items', 'status_history')

    def get_serializer_class(self):
        if self.action == 'create':
            return CreateOrderSerializer
        return OrderSerializer

    @extend_schema(tags=['Orders'], summary='Criar encomenda a partir do carrinho')
    @transaction.atomic
    def create(self, request):
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Buscar carrinho
        try:
            cart = Cart.objects.get(user=request.user)
        except Cart.DoesNotExist:
            return Response({'error': 'Carrinho vazio.'}, status=status.HTTP_400_BAD_REQUEST)

        cart_items = cart.items.select_related('product', 'variant').all()
        if not cart_items.exists():
            return Response({'error': 'Carrinho vazio.'}, status=status.HTTP_400_BAD_REQUEST)

        # Buscar endereço
        try:
            address = Address.objects.get(id=serializer.validated_data['address_id'], user=request.user)
        except Address.DoesNotExist:
            return Response({'error': 'Endereço não encontrado.'}, status=status.HTTP_404_NOT_FOUND)

        # Calcular totais
        subtotal = sum(item.subtotal for item in cart_items)
        shipping = 1500 if subtotal < 10000 else 0  # Frete grátis acima de 10.000 AOA
        total    = subtotal + shipping

        # Criar encomenda
        order = Order.objects.create(
            user           = request.user,
            shipping_name  = request.user.get_full_name(),
            shipping_email = request.user.email,
            shipping_phone = request.user.phone,
            shipping_street= address.street,
            shipping_number= address.number,
            shipping_city  = address.city,
            shipping_province = address.province,
            shipping_postal_code = address.postal_code,
            shipping_country = address.country,
            subtotal       = subtotal,
            shipping_cost  = shipping,
            total          = total,
            notes          = serializer.validated_data.get('notes', ''),
        )

        # Criar itens da encomenda
        for item in cart_items:
            OrderItem.objects.create(
                order        = order,
                product      = item.product,
                product_name = item.product.name,
                product_sku  = item.product.sku,
                variant_info = str(item.variant) if item.variant else '',
                quantity     = item.quantity,
                unit_price   = item.unit_price,
            )
            # Baixar stock
            item.product.stock -= item.quantity
            item.product.save()

        # Limpar carrinho
        cart.items.all().delete()

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

    @extend_schema(tags=['Orders'], summary='Cancelar encomenda')
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        order = self.get_object()
        if order.status not in ['pending', 'confirmed']:
            return Response(
                {'error': 'Apenas encomendas pendentes ou confirmadas podem ser canceladas.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        old_status   = order.status
        order.status = 'cancelled'
        order.save()
        OrderStatusHistory.objects.create(
            order      = order,
            old_status = old_status,
            new_status = 'cancelled',
            note       = 'Cancelada pelo utilizador.',
            created_by = request.user,
        )
        return Response({'message': 'Encomenda cancelada.'})

    @extend_schema(tags=['Orders'], summary='Atualizar estado (admin)')
    @action(detail=True, methods=['patch'], permission_classes=[IsAdminUser])
    def update_status(self, request, pk=None):
        order      = self.get_object()
        new_status = request.data.get('status')
        note       = request.data.get('note', '')
        if new_status not in [s.value for s in Order.Status]:
            return Response({'error': 'Estado inválido.'}, status=status.HTTP_400_BAD_REQUEST)
        old_status   = order.status
        order.status = new_status
        order.save()
        OrderStatusHistory.objects.create(
            order=order, old_status=old_status, new_status=new_status,
            note=note, created_by=request.user,
        )
        return Response(OrderSerializer(order).data)
