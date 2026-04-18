"""
Views - App Products
"""
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly, IsAdminUser, AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, extend_schema_view
import django_filters

from .models import Category, Product, Review
from .serializers import (
    CategorySerializer, ProductListSerializer,
    ProductDetailSerializer, ReviewSerializer,
)


class ProductFilter(django_filters.FilterSet):
    """Filtros avançados para produtos."""
    min_price   = django_filters.NumberFilter(field_name='price', lookup_expr='gte')
    max_price   = django_filters.NumberFilter(field_name='price', lookup_expr='lte')
    in_stock    = django_filters.BooleanFilter(method='filter_in_stock')
    on_sale     = django_filters.BooleanFilter(method='filter_on_sale')
    category    = django_filters.CharFilter(field_name='category__slug')

    class Meta:
        model  = Product
        fields = ['status', 'is_featured', 'category', 'min_price', 'max_price']

    def filter_in_stock(self, queryset, name, value):
        if value:
            return queryset.filter(stock__gt=0)
        return queryset.filter(stock=0)

    def filter_on_sale(self, queryset, name, value):
        if value:
            return queryset.filter(sale_price__isnull=False)
        return queryset


@extend_schema(tags=['Products'])
class CategoryViewSet(viewsets.ModelViewSet):
    """CRUD de categorias de produtos."""
    queryset         = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field     = 'slug'

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdminUser()]
        return [AllowAny()]


@extend_schema(tags=['Products'])
class ProductViewSet(viewsets.ModelViewSet):
    """CRUD de produtos com filtros, pesquisa e ordenação."""
    queryset = Product.objects.filter(status='active').select_related(
        'category'
    ).prefetch_related('images', 'variants', 'reviews')

    filter_backends  = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class  = ProductFilter
    search_fields    = ['name', 'description', 'sku', 'category__name']
    ordering_fields  = ['price', 'created_at', 'name']
    ordering         = ['-created_at']
    lookup_field     = 'slug'

    def get_serializer_class(self):
        if self.action == 'list':
            return ProductListSerializer
        return ProductDetailSerializer

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdminUser()]
        return [AllowAny()]

    @extend_schema(summary='Produtos em destaque')
    @action(detail=False, methods=['get'])
    def featured(self, request):
        qs = self.get_queryset().filter(is_featured=True)
        serializer = ProductListSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)

    @extend_schema(summary='Produtos em promoção')
    @action(detail=False, methods=['get'])
    def on_sale(self, request):
        qs = self.get_queryset().filter(sale_price__isnull=False)
        serializer = ProductListSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)

    @extend_schema(summary='Avaliações do produto')
    @action(detail=True, methods=['get', 'post'], permission_classes=[IsAuthenticatedOrReadOnly])
    def reviews(self, request, slug=None):
        product = self.get_object()
        if request.method == 'GET':
            reviews  = product.reviews.all()
            serializer = ReviewSerializer(reviews, many=True)
            return Response(serializer.data)
        # POST - criar avaliação
        serializer = ReviewSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save(product=product)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
