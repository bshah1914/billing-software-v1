class Company {
  final int id;
  final String name;
  final String? email;
  final String? phone;
  final String? website;
  final String? taxNumber;
  final String? registrationNumber;
  final String? addressLine1;
  final String? addressLine2;
  final String? city;
  final String? state;
  final String? postalCode;
  final String? country;
  final String? logoUrl;
  final String currency;
  final String? invoicePrefix;
  final int? nextInvoiceNumber;
  final String? paymentTerms;
  final String? notes;
  final DateTime createdAt;
  final DateTime? updatedAt;

  Company({
    required this.id,
    required this.name,
    this.email,
    this.phone,
    this.website,
    this.taxNumber,
    this.registrationNumber,
    this.addressLine1,
    this.addressLine2,
    this.city,
    this.state,
    this.postalCode,
    this.country,
    this.logoUrl,
    this.currency = 'USD',
    this.invoicePrefix,
    this.nextInvoiceNumber,
    this.paymentTerms,
    this.notes,
    required this.createdAt,
    this.updatedAt,
  });

  factory Company.fromJson(Map<String, dynamic> json) {
    return Company(
      id: json['id'] as int,
      name: json['name'] as String,
      email: json['email'] as String?,
      phone: json['phone'] as String?,
      website: json['website'] as String?,
      taxNumber: json['tax_number'] as String? ?? json['taxNumber'] as String?,
      registrationNumber: json['registration_number'] as String? ?? json['registrationNumber'] as String?,
      addressLine1: json['address_line_1'] as String? ?? json['addressLine1'] as String?,
      addressLine2: json['address_line_2'] as String? ?? json['addressLine2'] as String?,
      city: json['city'] as String?,
      state: json['state'] as String?,
      postalCode: json['postal_code'] as String? ?? json['postalCode'] as String?,
      country: json['country'] as String?,
      logoUrl: json['logo_url'] as String? ?? json['logoUrl'] as String?,
      currency: json['currency'] as String? ?? 'USD',
      invoicePrefix: json['invoice_prefix'] as String? ?? json['invoicePrefix'] as String?,
      nextInvoiceNumber: json['next_invoice_number'] as int? ?? json['nextInvoiceNumber'] as int?,
      paymentTerms: json['payment_terms'] as String? ?? json['paymentTerms'] as String?,
      notes: json['notes'] as String?,
      createdAt: DateTime.parse(json['created_at'] as String? ?? json['createdAt'] as String? ?? DateTime.now().toIso8601String()),
      updatedAt: json['updated_at'] != null ? DateTime.parse(json['updated_at'] as String) : null,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'email': email,
      'phone': phone,
      'website': website,
      'tax_number': taxNumber,
      'registration_number': registrationNumber,
      'address_line_1': addressLine1,
      'address_line_2': addressLine2,
      'city': city,
      'state': state,
      'postal_code': postalCode,
      'country': country,
      'logo_url': logoUrl,
      'currency': currency,
      'invoice_prefix': invoicePrefix,
      'next_invoice_number': nextInvoiceNumber,
      'payment_terms': paymentTerms,
      'notes': notes,
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt?.toIso8601String(),
    };
  }

  String get fullAddress {
    final parts = <String>[];
    if (addressLine1 != null && addressLine1!.isNotEmpty) parts.add(addressLine1!);
    if (addressLine2 != null && addressLine2!.isNotEmpty) parts.add(addressLine2!);
    if (city != null && city!.isNotEmpty) parts.add(city!);
    if (state != null && state!.isNotEmpty) parts.add(state!);
    if (postalCode != null && postalCode!.isNotEmpty) parts.add(postalCode!);
    if (country != null && country!.isNotEmpty) parts.add(country!);
    return parts.join(', ');
  }
}
