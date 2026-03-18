class Client {
  final int id;
  final int companyId;
  final String name;
  final String? contactPerson;
  final String email;
  final String? phone;
  final String? website;
  final String? taxNumber;
  final String? addressLine1;
  final String? addressLine2;
  final String? city;
  final String? state;
  final String? postalCode;
  final String? country;
  final String? notes;
  final bool isActive;
  final double totalRevenue;
  final double outstandingAmount;
  final int invoiceCount;
  final DateTime createdAt;
  final DateTime? updatedAt;

  Client({
    required this.id,
    required this.companyId,
    required this.name,
    this.contactPerson,
    required this.email,
    this.phone,
    this.website,
    this.taxNumber,
    this.addressLine1,
    this.addressLine2,
    this.city,
    this.state,
    this.postalCode,
    this.country,
    this.notes,
    this.isActive = true,
    this.totalRevenue = 0,
    this.outstandingAmount = 0,
    this.invoiceCount = 0,
    required this.createdAt,
    this.updatedAt,
  });

  factory Client.fromJson(Map<String, dynamic> json) {
    return Client(
      id: json['id'] as int,
      companyId: json['company_id'] as int? ?? json['companyId'] as int? ?? 0,
      name: json['name'] as String,
      contactPerson: json['contact_person'] as String? ?? json['contactPerson'] as String?,
      email: json['email'] as String? ?? '',
      phone: json['phone'] as String?,
      website: json['website'] as String?,
      taxNumber: json['tax_number'] as String? ?? json['taxNumber'] as String?,
      addressLine1: json['address_line_1'] as String? ?? json['addressLine1'] as String?,
      addressLine2: json['address_line_2'] as String? ?? json['addressLine2'] as String?,
      city: json['city'] as String?,
      state: json['state'] as String?,
      postalCode: json['postal_code'] as String? ?? json['postalCode'] as String?,
      country: json['country'] as String?,
      notes: json['notes'] as String?,
      isActive: json['is_active'] as bool? ?? true,
      totalRevenue: (json['total_revenue'] ?? json['totalRevenue'] ?? 0).toDouble(),
      outstandingAmount: (json['outstanding_amount'] ?? json['outstandingAmount'] ?? 0).toDouble(),
      invoiceCount: json['invoice_count'] as int? ?? json['invoiceCount'] as int? ?? 0,
      createdAt: DateTime.parse(json['created_at'] as String? ?? json['createdAt'] as String? ?? DateTime.now().toIso8601String()),
      updatedAt: json['updated_at'] != null ? DateTime.parse(json['updated_at'] as String) : null,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'company_id': companyId,
      'name': name,
      'contact_person': contactPerson,
      'email': email,
      'phone': phone,
      'website': website,
      'tax_number': taxNumber,
      'address_line_1': addressLine1,
      'address_line_2': addressLine2,
      'city': city,
      'state': state,
      'postal_code': postalCode,
      'country': country,
      'notes': notes,
      'is_active': isActive,
    };
  }

  String get initials {
    final parts = name.trim().split(' ');
    if (parts.length >= 2) {
      return '${parts.first[0]}${parts.last[0]}'.toUpperCase();
    }
    return name.isNotEmpty ? name[0].toUpperCase() : '?';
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
