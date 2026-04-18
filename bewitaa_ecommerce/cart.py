"""
App Cart - Carrinho de Compras Bewitaa
Models, Serializers e Views
"""
# ── models.py ────────────────────────────────────────────────
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class Cart(models.Model):
    """Carrinho de compras associado ao utilizador."""
    user       = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Carrinho'

    def __str__(self):
        return f'Carrinho de {self.user.get_full_name()}'

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def subtotal(self):
        return sum(item.subtotal for item in self.items.all())

    @property
    def total(self):
        # Pode incluir frete, descontos, etc.
        return self.subtotal


class CartItem(models.Model):
    """Item dentro do carrinho."""
    cart     = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product  = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    variant  = models.ForeignKey('products.ProductVariant', on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['cart', 'product', 'variant']
        verbose_name    = 'Item do carrinho'

    def __str__(self):
        return f'{self.quantity}x {self.product.name}'

    @property
    def unit_price(self):
        base = self.product.current_price
        if self.variant:
            base += self.variant.price_diff
        return base

    @property
    def subtotal(self):
        return self.unit_price * self.quantity


# ── serializers.py ───────────────────────────────────────────
from rest_framework import serializers
from apps.products.serializers import ProductListSerializer


class CartItemSerializer(serializers.ModelSerializer):
    product_detail = ProductListSerializer(source='product', read_only=True)
    unit_price     = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    subtotal       = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model  = CartItem
        fields = ['id', 'product', 'product_detail', 'variant', 'quantity', 'unit_price', 'subtotal', 'added_at']
        read_only_fields = ['added_at']


class CartSerializer(serializers.ModelSerializer):
    items       = CartItemSerializer(many=True, read_only=True)
    total_items = serializers.IntegerField(read_only=True)
    subtotal    = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total       = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model  = Cart
        fields = ['id', 'items', 'total_items', 'subtotal', 'total', 'updated_at']


# ── views.py ─────────────────────────────────────────────────
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema


class CartViewSet(viewsets.GenericViewSet):
    """Gestão do carrinho de compras."""
    permission_classes = [IsAuthenticated]
    serializer_class   = CartSerializer

    def get_cart(self):
        cart, _ = Cart.objects.get_or_create(user=self.request.user)
        return cart

    @extend_schema(summary='Ver carrinho')
    @action(detail=False, methods=['get'])
    def my_cart(self, request):
        cart       = self.get_cart()
        serializer = CartSerializer(cart)
        return Response(serializer.data)

    @extend_schema(summary='Adicionar produto ao carrinho')
    @action(detail=False, methods=['post'], url_path='add')
    def add_item(self, request):
        cart       = self.get_cart()
        product_id = request.data.get('product_id')
        variant_id = request.data.get('variant_id')
        quantity   = int(request.data.get('quantity', 1))

        try:
            from apps.products.models import Product, ProductVariant
            product = Product.objects.get(id=product_id, status='active')
        except Product.DoesNotExist:
            return Response({'error': 'Produto não encontrado.'}, status=status.HTTP_404_NOT_FOUND)

        if not product.in_stock:
            return Response({'error': 'Produto sem stock.'}, status=status.HTTP_400_BAD_REQUEST)

        variant = None
        if variant_id:
            try:
                variant = ProductVariant.objects.get(id=variant_id, product=product)
            except ProductVariant.DoesNotExist:
                return Response({'error': 'Variante não encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        item, created = CartItem.objects.get_or_create(
            cart=cart, product=product, variant=variant,
            defaults={'quantity': quantity}
        )
        if not created:
            item.quantity += quantity
            item.save()

        return Response(CartSerializer(cart).data, status=status.HTTP_200_OK)

    @extend_schema(summary='Atualizar quantidade do item')
    @action(detail=False, methods=['patch'], url_path='update/(?P<item_id>[^/.]+)')
    def update_item(self, request, item_id=None):
        cart = self.get_cart()
        try:
            item = cart.items.get(id=item_id)
        except CartItem.DoesNotExist:
            return Response({'error': 'Item não encontrado.'}, status=status.HTTP_404_NOT_FOUND)

        quantity = int(request.data.get('quantity', 1))
        if quantity <= 0:
            item.delete()
            return Response({'message': 'Item removido do carrinho.'})
        item.quantity = quantity
        item.save()
        return Response(CartSerializer(cart).data)

    @extend_schema(summary='Remover item do carrinho')
    @action(detail=False, methods=['delete'], url_path='remove/(?P<item_id>[^/.]+)')
    def remove_item(self, request, item_id=None):
        cart = self.get_cart()
        try:
            item = cart.items.get(id=item_id)
            item.delete()
        except CartItem.DoesNotExist:
            return Response({'error': 'Item não encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(CartSerializer(cart).data)

    @extend_schema(summary='Esvaziar carrinho')
    @action(detail=False, methods=['delete'], url_path='clear')
    def clear(self, request):
        cart = self.get_cart()
        cart.items.all().delete()
        return Response({'message': 'Carrinho esvaziado.'})
