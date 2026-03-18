class InvoiceItem {
  final int? id;
  final int? invoiceId;
  final int? productId;
  final String description;
  final double quantity;
  final double unitPrice;
  final double taxRate;
  final double amount;
  final double taxAmount;
  final double totalAmount;

  InvoiceItem({
    this.id,
    this.invoiceId,
    this.productId,
    required this.description,
    required this.quantity,
    required this.unitPrice,
    this.taxRate = 0,
    double? amount,
    double? taxAmount,
    double? totalAmount,
  })  : amount = amount ?? (quantity * unitPrice),
        taxAmount = taxAmount ?? ((quantity * unitPrice) * taxRate / 100),
        totalAmount = totalAmount ?? ((quantity * unitPrice) * (1 + taxRate / 100));

  factory InvoiceItem.fromJson(Map<String, dynamic> json) {
    return InvoiceItem(
      id: json['id'] as int?,
      invoiceId: json['invoice_id'] as int? ?? json['invoiceId'] as int?,
      productId: json['product_id'] as int? ?? json['productId'] as int?,
      description: json['description'] as String? ?? '',
      quantity: (json['quantity'] ?? 1).toDouble(),
      unitPrice: (json['unit_price'] ?? json['unitPrice'] ?? 0).toDouble(),
      taxRate: (json['tax_rate'] ?? json['taxRate'] ?? 0).toDouble(),
      amount: (json['amount'] ?? 0).toDouble(),
      taxAmount: (json['tax_amount'] ?? json['taxAmount'] ?? 0).toDouble(),
      totalAmount: (json['total_amount'] ?? json['totalAmount'] ?? 0).toDouble(),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      if (id != null) 'id': id,
      if (productId != null) 'product_id': productId,
      'description': description,
      'quantity': quantity,
      'unit_price': unitPrice,
      'tax_rate': taxRate,
      'amount': amount,
      'tax_amount': taxAmount,
      'total_amount': totalAmount,
    };
  }

  InvoiceItem copyWith({
    int? id,
    int? invoiceId,
    int? productId,
    String? description,
    double? quantity,
    double? unitPrice,
    double? taxRate,
  }) {
    final newQty = quantity ?? this.quantity;
    final newPrice = unitPrice ?? this.unitPrice;
    final newTaxRate = taxRate ?? this.taxRate;
    final newAmount = newQty * newPrice;
    final newTaxAmount = newAmount * newTaxRate / 100;

    return InvoiceItem(
      id: id ?? this.id,
      invoiceId: invoiceId ?? this.invoiceId,
      productId: productId ?? this.productId,
      description: description ?? this.description,
      quantity: newQty,
      unitPrice: newPrice,
      taxRate: newTaxRate,
      amount: newAmount,
      taxAmount: newTaxAmount,
      totalAmount: newAmount + newTaxAmount,
    );
  }
}

enum InvoiceStatus {
  draft,
  sent,
  paid,
  overdue,
  partiallyPaid,
  cancelled;

  String get displayName {
    switch (this) {
      case InvoiceStatus.draft:
        return 'Draft';
      case InvoiceStatus.sent:
        return 'Sent';
      case InvoiceStatus.paid:
        return 'Paid';
      case InvoiceStatus.overdue:
        return 'Overdue';
      case InvoiceStatus.partiallyPaid:
        return 'Partially Paid';
      case InvoiceStatus.cancelled:
        return 'Cancelled';
    }
  }

  static InvoiceStatus fromString(String status) {
    switch (status.toLowerCase().replaceAll(' ', '_').replaceAll('-', '_')) {
      case 'draft':
        return InvoiceStatus.draft;
      case 'sent':
        return InvoiceStatus.sent;
      case 'paid':
        return InvoiceStatus.paid;
      case 'overdue':
        return InvoiceStatus.overdue;
      case 'partially_paid':
        return InvoiceStatus.partiallyPaid;
      case 'cancelled':
      case 'canceled':
        return InvoiceStatus.cancelled;
      default:
        return InvoiceStatus.draft;
    }
  }
}

class Invoice {
  final int id;
  final int companyId;
  final int clientId;
  final String? clientName;
  final String invoiceNumber;
  final InvoiceStatus status;
  final DateTime issueDate;
  final DateTime dueDate;
  final double subtotal;
  final double taxTotal;
  final double discountAmount;
  final double totalAmount;
  final double paidAmount;
  final double balanceDue;
  final String currency;
  final String? notes;
  final String? terms;
  final List<InvoiceItem> items;
  final DateTime createdAt;
  final DateTime? updatedAt;
  final DateTime? sentAt;
  final DateTime? paidAt;

  Invoice({
    required this.id,
    required this.companyId,
    required this.clientId,
    this.clientName,
    required this.invoiceNumber,
    this.status = InvoiceStatus.draft,
    required this.issueDate,
    required this.dueDate,
    this.subtotal = 0,
    this.taxTotal = 0,
    this.discountAmount = 0,
    this.totalAmount = 0,
    this.paidAmount = 0,
    this.balanceDue = 0,
    this.currency = 'USD',
    this.notes,
    this.terms,
    this.items = const [],
    required this.createdAt,
    this.updatedAt,
    this.sentAt,
    this.paidAt,
  });

  factory Invoice.fromJson(Map<String, dynamic> json) {
    return Invoice(
      id: json['id'] as int,
      companyId: json['company_id'] as int? ?? json['companyId'] as int? ?? 0,
      clientId: json['client_id'] as int? ?? json['clientId'] as int? ?? 0,
      clientName: json['client_name'] as String? ?? json['clientName'] as String? ?? (json['client'] is Map ? json['client']['name'] as String? : null),
      invoiceNumber: json['invoice_number'] as String? ?? json['invoiceNumber'] as String? ?? '',
      status: InvoiceStatus.fromString(json['status'] as String? ?? 'draft'),
      issueDate: DateTime.parse(json['issue_date'] as String? ?? json['issueDate'] as String? ?? DateTime.now().toIso8601String()),
      dueDate: DateTime.parse(json['due_date'] as String? ?? json['dueDate'] as String? ?? DateTime.now().add(const Duration(days: 30)).toIso8601String()),
      subtotal: (json['subtotal'] ?? json['sub_total'] ?? 0).toDouble(),
      taxTotal: (json['tax_total'] ?? json['taxTotal'] ?? json['tax_amount'] ?? 0).toDouble(),
      discountAmount: (json['discount_amount'] ?? json['discountAmount'] ?? 0).toDouble(),
      totalAmount: (json['total_amount'] ?? json['totalAmount'] ?? json['total'] ?? 0).toDouble(),
      paidAmount: (json['paid_amount'] ?? json['paidAmount'] ?? 0).toDouble(),
      balanceDue: (json['balance_due'] ?? json['balanceDue'] ?? 0).toDouble(),
      currency: json['currency'] as String? ?? 'USD',
      notes: json['notes'] as String?,
      terms: json['terms'] as String?,
      items: json['items'] != null
          ? (json['items'] as List).map((e) => InvoiceItem.fromJson(e as Map<String, dynamic>)).toList()
          : [],
      createdAt: DateTime.parse(json['created_at'] as String? ?? json['createdAt'] as String? ?? DateTime.now().toIso8601String()),
      updatedAt: json['updated_at'] != null ? DateTime.parse(json['updated_at'] as String) : null,
      sentAt: json['sent_at'] != null ? DateTime.parse(json['sent_at'] as String) : null,
      paidAt: json['paid_at'] != null ? DateTime.parse(json['paid_at'] as String) : null,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'company_id': companyId,
      'client_id': clientId,
      'invoice_number': invoiceNumber,
      'status': status.name,
      'issue_date': issueDate.toIso8601String().split('T')[0],
      'due_date': dueDate.toIso8601String().split('T')[0],
      'subtotal': subtotal,
      'tax_total': taxTotal,
      'discount_amount': discountAmount,
      'total_amount': totalAmount,
      'currency': currency,
      'notes': notes,
      'terms': terms,
      'items': items.map((e) => e.toJson()).toList(),
    };
  }

  bool get isDraft => status == InvoiceStatus.draft;
  bool get isSent => status == InvoiceStatus.sent;
  bool get isPaid => status == InvoiceStatus.paid;
  bool get isOverdue => status == InvoiceStatus.overdue;
  bool get isPartiallyPaid => status == InvoiceStatus.partiallyPaid;
  bool get isCancelled => status == InvoiceStatus.cancelled;

  int get daysUntilDue => dueDate.difference(DateTime.now()).inDays;
  bool get isPastDue => dueDate.isBefore(DateTime.now()) && !isPaid && !isCancelled;
}
