"""
App Payments - Integração de Pagamentos Bewitaa
Suporta Stripe (cartão) + Referência Multicaixa (Angola)
"""
import stripe
import uuid
from django.conf import settings
from django.db import models
from rest_framework import serializers, viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from drf_spectacular.utils import extend_schema

stripe.api_key = settings.STRIPE_SECRET_KEY


# ── MODELS ───────────────────────────────────────────────────
class Payment(models.Model):
    """Registo de pagamento de uma encomenda."""

    class Method(models.TextChoices):
        STRIPE    = 'stripe',    'Cartão (Stripe)'
        MULTICAIXA = 'multicaixa', 'Multicaixa Express'
        TRANSFER  = 'transfer',  'Transferência Bancária'

    class Status(models.TextChoices):
        PENDING   = 'pending',   'Pendente'
        COMPLETED = 'completed', 'Concluído'
        FAILED    = 'failed',    'Falhado'
        REFUNDED  = 'refunded',  'Reembolsado'

    order           = models.ForeignKey('orders.Order', on_delete=models.PROTECT, related_name='payments')
    payment_method  = models.CharField(max_length=15, choices=Method.choices)
    status          = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    amount          = models.DecimalField(max_digits=10, decimal_places=2)
    currency        = models.CharField(max_length=5, default='AOA')
    transaction_id  = models.CharField(max_length=255, unique=True, blank=True)
    gateway_response = models.JSONField(default=dict, blank=True)
    created_at      = models.DateTimeField(auto_now_add=True)
    updated_at      = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name        = 'Pagamento'
        verbose_name_plural = 'Pagamentos'
        ordering            = ['-created_at']

    def __str__(self):
        return f'Pagamento {self.transaction_id} - {self.order.order_number}'

    def save(self, *args, **kwargs):
        if not self.transaction_id:
            self.transaction_id = f"BWT-PAY-{uuid.uuid4().hex[:12].upper()}"
        super().save(*args, **kwargs)


# ── SERIALIZERS ──────────────────────────────────────────────
class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Payment
        fields = '__all__'
        read_only_fields = ['transaction_id', 'status', 'gateway_response', 'created_at']


class CreateStripePaymentSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()


class MulticaixaPaymentSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    phone    = serializers.CharField(max_length=20, help_text='Número de telefone Multicaixa')


# ── VIEWS ────────────────────────────────────────────────────
class PaymentViewSet(viewsets.GenericViewSet):
    """Endpoints de pagamento do e-commerce Bewitaa."""
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Payment.objects.filter(order__user=self.request.user)

    @extend_schema(tags=['Payments'], summary='Iniciar pagamento Stripe (cartão)')
    @action(detail=False, methods=['post'], url_path='stripe/create-intent')
    def create_stripe_intent(self, request):
        """Cria um PaymentIntent no Stripe para pagamento com cartão."""
        from apps.orders.orders import Order
        serializer = CreateStripePaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order = Order.objects.get(id=serializer.validated_data['order_id'], user=request.user)
        except Order.DoesNotExist:
            return Response({'error': 'Encomenda não encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        if order.payment_status == 'paid':
            return Response({'error': 'Encomenda já paga.'}, status=status.HTTP_400_BAD_REQUEST)

        # Criar PaymentIntent no Stripe
        # Stripe trabalha em centavos/cêntimos
        amount_cents = int(order.total * 100)

        intent = stripe.PaymentIntent.create(
            amount   = amount_cents,
            currency = 'usd',  # Stripe não suporta AOA; usar USD como proxy
            metadata = {
                'order_number': order.order_number,
                'user_email':   request.user.email,
            },
        )

        payment = Payment.objects.create(
            order          = order,
            payment_method = Payment.Method.STRIPE,
            amount         = order.total,
            gateway_response = {'payment_intent_id': intent.id},
        )

        return Response({
            'client_secret':   intent.client_secret,
            'payment_id':      payment.id,
            'transaction_id':  payment.transaction_id,
            'amount':          order.total,
        })

    @extend_schema(tags=['Payments'], summary='Confirmar pagamento Stripe (webhook)')
    @action(detail=False, methods=['post'], url_path='stripe/webhook', permission_classes=[AllowAny])
    def stripe_webhook(self, request):
        """Webhook chamado pelo Stripe após confirmação do pagamento."""
        payload    = request.body
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE', '')

        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
            )
        except (ValueError, stripe.error.SignatureVerificationError):
            return Response(status=status.HTTP_400_BAD_REQUEST)

        if event['type'] == 'payment_intent.succeeded':
            payment_intent = event['data']['object']
            self._handle_payment_success(payment_intent)

        elif event['type'] == 'payment_intent.payment_failed':
            payment_intent = event['data']['object']
            self._handle_payment_failure(payment_intent)

        return Response({'received': True})

    def _handle_payment_success(self, payment_intent):
        """Marca a encomenda como paga."""
        from apps.orders.orders import Order
        try:
            payment = Payment.objects.get(
                gateway_response__payment_intent_id=payment_intent['id']
            )
            payment.status = Payment.Status.COMPLETED
            payment.gateway_response['confirmed'] = True
            payment.save()

            order = payment.order
            order.payment_status = 'paid'
            order.status = 'confirmed'
            order.save()
        except Payment.DoesNotExist:
            pass

    def _handle_payment_failure(self, payment_intent):
        try:
            payment = Payment.objects.get(
                gateway_response__payment_intent_id=payment_intent['id']
            )
            payment.status = Payment.Status.FAILED
            payment.save()
        except Payment.DoesNotExist:
            pass

    @extend_schema(tags=['Payments'], summary='Iniciar pagamento Multicaixa Express')
    @action(detail=False, methods=['post'], url_path='multicaixa/request')
    def multicaixa_request(self, request):
        """
        Inicia um pagamento via Multicaixa Express (simulação).
        Em produção, integrar com a API da EMIS Angola.
        """
        from apps.orders.orders import Order
        serializer = MulticaixaPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order = Order.objects.get(id=serializer.validated_data['order_id'], user=request.user)
        except Order.DoesNotExist:
            return Response({'error': 'Encomenda não encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        # Referência simulada (em produção, chamar API EMIS)
        reference = f"{order.order_number[-6:]}{uuid.uuid4().hex[:4].upper()}"

        payment = Payment.objects.create(
            order          = order,
            payment_method = Payment.Method.MULTICAIXA,
            amount         = order.total,
            currency       = 'AOA',
            gateway_response = {
                'reference': reference,
                'phone':     serializer.validated_data['phone'],
            },
        )

        return Response({
            'message':   'Referência Multicaixa gerada. Confirme o pagamento no seu telemóvel.',
            'reference': reference,
            'amount':    order.total,
            'currency':  'AOA',
            'expires_in': '30 minutos',
        })

    @extend_schema(tags=['Payments'], summary='Histórico de pagamentos')
    @action(detail=False, methods=['get'])
    def history(self, request):
        payments   = self.get_queryset()
        serializer = PaymentSerializer(payments, many=True)
        return Response(serializer.data)
