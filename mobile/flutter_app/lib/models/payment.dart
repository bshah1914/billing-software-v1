enum PaymentMethod {
  bankTransfer,
  creditCard,
  debitCard,
  cash,
  check,
  paypal,
  stripe,
  other;

  String get displayName {
    switch (this) {
      case PaymentMethod.bankTransfer:
        return 'Bank Transfer';
      case PaymentMethod.creditCard:
        return 'Credit Card';
      case PaymentMethod.debitCard:
        return 'Debit Card';
      case PaymentMethod.cash:
        return 'Cash';
      case PaymentMethod.check:
        return 'Check';
      case PaymentMethod.paypal:
        return 'PayPal';
      case PaymentMethod.stripe:
        return 'Stripe';
      case PaymentMethod.other:
        return 'Other';
    }
  }

  String get iconName {
    switch (this) {
      case PaymentMethod.bankTransfer:
        return 'account_balance';
      case PaymentMethod.creditCard:
      case PaymentMethod.debitCard:
        return 'credit_card';
      case PaymentMethod.cash:
        return 'payments';
      case PaymentMethod.check:
        return 'receipt_long';
      case PaymentMethod.paypal:
      case PaymentMethod.stripe:
        return 'payment';
      case PaymentMethod.other:
        return 'attach_money';
    }
  }

  static PaymentMethod fromString(String method) {
    switch (method.toLowerCase().replaceAll(' ', '_').replaceAll('-', '_')) {
      case 'bank_transfer':
        return PaymentMethod.bankTransfer;
      case 'credit_card':
        return PaymentMethod.creditCard;
      case 'debit_card':
        return PaymentMethod.debitCard;
      case 'cash':
        return PaymentMethod.cash;
      case 'check':
      case 'cheque':
        return PaymentMethod.check;
      case 'paypal':
        return PaymentMethod.paypal;
      case 'stripe':
        return PaymentMethod.stripe;
      default:
        return PaymentMethod.other;
    }
  }
}

class Payment {
  final int id;
  final int invoiceId;
  final int? companyId;
  final String? invoiceNumber;
  final String? clientName;
  final double amount;
  final String currency;
  final PaymentMethod method;
  final DateTime paymentDate;
  final String? referenceNumber;
  final String? notes;
  final String? transactionId;
  final DateTime createdAt;
  final DateTime? updatedAt;

  Payment({
    required this.id,
    required this.invoiceId,
    this.companyId,
    this.invoiceNumber,
    this.clientName,
    required this.amount,
    this.currency = 'USD',
    this.method = PaymentMethod.bankTransfer,
    required this.paymentDate,
    this.referenceNumber,
    this.notes,
    this.transactionId,
    required this.createdAt,
    this.updatedAt,
  });

  factory Payment.fromJson(Map<String, dynamic> json) {
    return Payment(
      id: json['id'] as int,
      invoiceId: json['invoice_id'] as int? ?? json['invoiceId'] as int? ?? 0,
      companyId: json['company_id'] as int? ?? json['companyId'] as int?,
      invoiceNumber: json['invoice_number'] as String? ?? json['invoiceNumber'] as String? ?? (json['invoice'] is Map ? json['invoice']['invoice_number'] as String? : null),
      clientName: json['client_name'] as String? ?? json['clientName'] as String? ?? (json['invoice'] is Map && json['invoice']['client'] is Map ? json['invoice']['client']['name'] as String? : null),
      amount: (json['amount'] ?? 0).toDouble(),
      currency: json['currency'] as String? ?? 'USD',
      method: PaymentMethod.fromString(json['method'] as String? ?? json['payment_method'] as String? ?? 'other'),
      paymentDate: DateTime.parse(json['payment_date'] as String? ?? json['paymentDate'] as String? ?? DateTime.now().toIso8601String()),
      referenceNumber: json['reference_number'] as String? ?? json['referenceNumber'] as String?,
      notes: json['notes'] as String?,
      transactionId: json['transaction_id'] as String? ?? json['transactionId'] as String?,
      createdAt: DateTime.parse(json['created_at'] as String? ?? json['createdAt'] as String? ?? DateTime.now().toIso8601String()),
      updatedAt: json['updated_at'] != null ? DateTime.parse(json['updated_at'] as String) : null,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'invoice_id': invoiceId,
      'amount': amount,
      'currency': currency,
      'method': method.name,
      'payment_date': paymentDate.toIso8601String().split('T')[0],
      'reference_number': referenceNumber,
      'notes': notes,
      'transaction_id': transactionId,
    };
  }
}
