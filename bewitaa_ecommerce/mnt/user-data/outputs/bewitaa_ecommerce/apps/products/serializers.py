"""
Serializers + Views - App Products
"""
# ── serializers.py ──────────────────────────────────────────
from rest_framework import serializers
from .models import Category, Product, ProductImage, ProductVariant, Review


class CategorySerializer(serializers.ModelSerializer):
    children_count = serializers.SerializerMethodField()

    class Meta:
        model  = Category
        fields = ['id', 'name', 'slug', 'description', 'image', 'parent', 'children_count', 'is_active']

    def get_children_count(self, obj):
        return obj.children.filter(is_active=True).count()


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ProductImage
        fields = ['id', 'image', 'alt_text', 'is_primary', 'order']


class ProductVariantSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ProductVariant
        fields = ['id', 'name', 'value', 'stock', 'price_diff']


class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()

    class Meta:
        model  = Review
        fields = ['id', 'user_name', 'rating', 'title', 'comment', 'is_verified', 'created_at']
        read_only_fields = ['user_name', 'is_verified', 'created_at']

    def get_user_name(self, obj):
        return obj.user.get_full_name()

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class ProductListSerializer(serializers.ModelSerializer):
    """Serializer reduzido para listagem de produtos."""
    primary_image    = serializers.SerializerMethodField()
    category_name    = serializers.CharField(source='category.name', read_only=True)
    current_price    = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    discount_percentage = serializers.IntegerField(read_only=True)
    average_rating   = serializers.FloatField(read_only=True)
    in_stock         = serializers.BooleanField(read_only=True)

    class Meta:
        model  = Product
        fields = [
            'id', 'name', 'slug', 'category_name', 'price', 'sale_price',
            'current_price', 'discount_percentage', 'average_rating',
            'primary_image', 'in_stock', 'is_featured',
        ]

    def get_primary_image(self, obj):
        img = obj.images.filter(is_primary=True).first() or obj.images.first()
        return img.image.url if img else None


class ProductDetailSerializer(serializers.ModelSerializer):
    """Serializer completo para detalhe do produto."""
    images    = ProductImageSerializer(many=True, read_only=True)
    variants  = ProductVariantSerializer(many=True, read_only=True)
    reviews   = ReviewSerializer(many=True, read_only=True)
    category  = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source='category', write_only=True
    )
    current_price       = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    discount_percentage = serializers.IntegerField(read_only=True)
    average_rating      = serializers.FloatField(read_only=True)
    in_stock            = serializers.BooleanField(read_only=True)

    class Meta:
        model  = Product
        fields = [
            'id', 'name', 'slug', 'description', 'price', 'sale_price',
            'current_price', 'discount_percentage', 'average_rating',
            'stock', 'in_stock', 'sku', 'status', 'is_featured', 'weight',
            'category', 'category_id', 'images', 'variants', 'reviews',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['slug', 'created_at', 'updated_at']
