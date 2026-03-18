class Product {
  final int id;
  final int companyId;
  final String name;
  final String? description;
  final String? sku;
  final double unitPrice;
  final String unit;
  final double taxRate;
  final bool isActive;
  final String? category;
  final DateTime createdAt;
  final DateTime? updatedAt;

  Product({
    required this.id,
    required this.companyId,
    required this.name,
    this.description,
    this.sku,
    required this.unitPrice,
    this.unit = 'unit',
    this.taxRate = 0,
    this.isActive = true,
    this.category,
    required this.createdAt,
    this.updatedAt,
  });

  factory Product.fromJson(Map<String, dynamic> json) {
    return Product(
      id: json['id'] as int,
      companyId: json['company_id'] as int? ?? json['companyId'] as int? ?? 0,
      name: json['name'] as String,
      description: json['description'] as String?,
      sku: json['sku'] as String?,
      unitPrice: (json['unit_price'] ?? json['unitPrice'] ?? 0).toDouble(),
      unit: json['unit'] as String? ?? 'unit',
      taxRate: (json['tax_rate'] ?? json['taxRate'] ?? 0).toDouble(),
      isActive: json['is_active'] as bool? ?? true,
      category: json['category'] as String?,
      createdAt: DateTime.parse(json['created_at'] as String? ?? json['createdAt'] as String? ?? DateTime.now().toIso8601String()),
      updatedAt: json['updated_at'] != null ? DateTime.parse(json['updated_at'] as String) : null,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'company_id': companyId,
      'name': name,
      'description': description,
      'sku': sku,
      'unit_price': unitPrice,
      'unit': unit,
      'tax_rate': taxRate,
      'is_active': isActive,
      'category': category,
    };
  }

  Product copyWith({
    int? id,
    int? companyId,
    String? name,
    String? description,
    String? sku,
    double? unitPrice,
    String? unit,
    double? taxRate,
    bool? isActive,
    String? category,
    DateTime? createdAt,
    DateTime? updatedAt,
  }) {
    return Product(
      id: id ?? this.id,
      companyId: companyId ?? this.companyId,
      name: name ?? this.name,
      description: description ?? this.description,
      sku: sku ?? this.sku,
      unitPrice: unitPrice ?? this.unitPrice,
      unit: unit ?? this.unit,
      taxRate: taxRate ?? this.taxRate,
      isActive: isActive ?? this.isActive,
      category: category ?? this.category,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
    );
  }
}
