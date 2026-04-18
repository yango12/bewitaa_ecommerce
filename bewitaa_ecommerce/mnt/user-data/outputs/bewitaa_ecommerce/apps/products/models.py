"""
Models - App Products
Catálogo de produtos do e-commerce Bewitaa
"""
from django.db import models
from django.utils.text import slugify
from django.core.validators import MinValueValidator, MaxValueValidator


class Category(models.Model):
    """Categoria de produtos (ex: Moda, Electrónica, Casa)."""
    name        = models.CharField(max_length=100, unique=True, verbose_name='Nome')
    slug        = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True, verbose_name='Descrição')
    image       = models.ImageField(upload_to='categories/', blank=True, null=True)
    parent      = models.ForeignKey(
        'self', null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='children',
        verbose_name='Categoria pai'
    )
    is_active   = models.BooleanField(default=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name          = 'Categoria'
        verbose_name_plural   = 'Categorias'
        ordering              = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Product(models.Model):
    """Produto do catálogo Bewitaa."""

    class Status(models.TextChoices):
        ACTIVE   = 'active',   'Ativo'
        INACTIVE = 'inactive', 'Inativo'
        DRAFT    = 'draft',    'Rascunho'

    category    = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    name        = models.CharField(max_length=255, verbose_name='Nome')
    slug        = models.SlugField(max_length=280, unique=True, blank=True)
    description = models.TextField(verbose_name='Descrição')
    price       = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], verbose_name='Preço')
    sale_price  = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='Preço Promocional')
    stock       = models.PositiveIntegerField(default=0, verbose_name='Stock')
    sku         = models.CharField(max_length=100, unique=True, verbose_name='SKU')
    status      = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    is_featured = models.BooleanField(default=False, verbose_name='Destaque')
    weight      = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, verbose_name='Peso (kg)')
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name        = 'Produto'
        verbose_name_plural = 'Produtos'
        ordering            = ['-created_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def current_price(self):
        """Retorna o preço com desconto, se existir."""
        return self.sale_price if self.sale_price else self.price

    @property
    def discount_percentage(self):
        """Calcula a percentagem de desconto."""
        if self.sale_price and self.price > 0:
            return round(((self.price - self.sale_price) / self.price) * 100, 0)
        return 0

    @property
    def in_stock(self):
        return self.stock > 0

    @property
    def average_rating(self):
        reviews = self.reviews.all()
        if reviews.exists():
            return round(sum(r.rating for r in reviews) / reviews.count(), 1)
        return 0


class ProductImage(models.Model):
    """Imagens do produto."""
    product    = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image      = models.ImageField(upload_to='products/', verbose_name='Imagem')
    alt_text   = models.CharField(max_length=200, blank=True)
    is_primary = models.BooleanField(default=False, verbose_name='Imagem principal')
    order      = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f'Imagem de {self.product.name}'


class ProductVariant(models.Model):
    """
    Variações do produto (tamanho, cor, etc.).
    Exemplo: Camisola Azul - Tamanho M
    """
    product    = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    name       = models.CharField(max_length=100, verbose_name='Nome da variante')
    value      = models.CharField(max_length=100, verbose_name='Valor')
    stock      = models.PositiveIntegerField(default=0, verbose_name='Stock da variante')
    price_diff = models.DecimalField(
        max_digits=8, decimal_places=2, default=0,
        verbose_name='Diferença de preço'
    )

    class Meta:
        verbose_name        = 'Variante'
        verbose_name_plural = 'Variantes'
        unique_together     = ['product', 'name', 'value']

    def __str__(self):
        return f'{self.product.name} - {self.name}: {self.value}'


class Review(models.Model):
    """Avaliação do produto pelo utilizador."""
    from django.contrib.auth import get_user_model
    User = get_user_model()

    product    = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user       = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='reviews')
    rating     = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name='Avaliação (1-5)'
    )
    title      = models.CharField(max_length=200, verbose_name='Título')
    comment    = models.TextField(verbose_name='Comentário')
    is_verified = models.BooleanField(default=False, verbose_name='Compra verificada')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name        = 'Avaliação'
        verbose_name_plural = 'Avaliações'
        unique_together     = ['product', 'user']
        ordering            = ['-created_at']

    def __str__(self):
        return f'{self.user.get_full_name()} - {self.product.name} ({self.rating}★)'
