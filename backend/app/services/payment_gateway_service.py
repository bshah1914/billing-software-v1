"""Payment gateway integration service for Razorpay and Stripe."""

import logging
from decimal import Decimal
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class PaymentGatewayService:
    """Handles payment gateway integrations."""

    @staticmethod
    async def create_razorpay_order(
        amount: Decimal,
        currency: str = "INR",
        receipt: str = "",
        notes: Optional[dict] = None,
    ) -> dict:
        """Create a Razorpay order for payment collection."""
        if not settings.RAZORPAY_KEY_ID:
            raise ValueError("Razorpay is not configured")

        import razorpay
        client = razorpay.Client(
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
        )
        order_data = {
            "amount": int(amount * 100),  # Razorpay expects amount in paise
            "currency": currency,
            "receipt": receipt,
            "notes": notes or {},
        }
        order = client.order.create(data=order_data)
        return {
            "order_id": order["id"],
            "amount": amount,
            "currency": currency,
            "key_id": settings.RAZORPAY_KEY_ID,
            "provider": "razorpay",
        }

    @staticmethod
    async def create_stripe_session(
        amount: Decimal,
        currency: str = "INR",
        description: str = "",
        success_url: str = "",
        cancel_url: str = "",
    ) -> dict:
        """Create a Stripe checkout session."""
        if not settings.STRIPE_SECRET_KEY:
            raise ValueError("Stripe is not configured")

        import stripe
        stripe.api_key = settings.STRIPE_SECRET_KEY
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=[{
                "price_data": {
                    "currency": currency.lower(),
                    "product_data": {"name": description},
                    "unit_amount": int(amount * 100),
                },
                "quantity": 1,
            }],
            mode="payment",
            success_url=success_url,
            cancel_url=cancel_url,
        )
        return {
            "session_id": session.id,
            "checkout_url": session.url,
            "provider": "stripe",
        }

    @staticmethod
    async def verify_razorpay_payment(
        order_id: str,
        payment_id: str,
        signature: str,
    ) -> bool:
        """Verify a Razorpay payment signature."""
        if not settings.RAZORPAY_KEY_ID:
            return False
        try:
            import razorpay
            client = razorpay.Client(
                auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
            )
            client.utility.verify_payment_signature({
                "razorpay_order_id": order_id,
                "razorpay_payment_id": payment_id,
                "razorpay_signature": signature,
            })
            return True
        except Exception:
            return False
