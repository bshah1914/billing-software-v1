class RevenueDataPoint {
  final String label;
  final double amount;

  RevenueDataPoint({required this.label, required this.amount});

  factory RevenueDataPoint.fromJson(Map<String, dynamic> json) {
    return RevenueDataPoint(
      label: json['label'] as String? ?? json['month'] as String? ?? json['date'] as String? ?? '',
      amount: (json['amount'] ?? json['revenue'] ?? json['total'] ?? 0).toDouble(),
    );
  }
}

class RecentInvoice {
  final int id;
  final String invoiceNumber;
  final String clientName;
  final double totalAmount;
  final String status;
  final DateTime dueDate;

  RecentInvoice({
    required this.id,
    required this.invoiceNumber,
    required this.clientName,
    required this.totalAmount,
    required this.status,
    required this.dueDate,
  });

  factory RecentInvoice.fromJson(Map<String, dynamic> json) {
    return RecentInvoice(
      id: json['id'] as int,
      invoiceNumber: json['invoice_number'] as String? ?? json['invoiceNumber'] as String? ?? '',
      clientName: json['client_name'] as String? ?? json['clientName'] as String? ?? '',
      totalAmount: (json['total_amount'] ?? json['totalAmount'] ?? json['total'] ?? 0).toDouble(),
      status: json['status'] as String? ?? 'draft',
      dueDate: DateTime.parse(json['due_date'] as String? ?? json['dueDate'] as String? ?? DateTime.now().toIso8601String()),
    );
  }
}

class DashboardStats {
  final double totalRevenue;
  final double monthlyRevenue;
  final double outstandingAmount;
  final double overdueAmount;
  final int totalClients;
  final int activeClients;
  final int totalInvoices;
  final int draftInvoices;
  final int sentInvoices;
  final int paidInvoices;
  final int overdueInvoices;
  final double collectionRate;
  final List<RevenueDataPoint> revenueChart;
  final List<RecentInvoice> recentInvoices;

  DashboardStats({
    this.totalRevenue = 0,
    this.monthlyRevenue = 0,
    this.outstandingAmount = 0,
    this.overdueAmount = 0,
    this.totalClients = 0,
    this.activeClients = 0,
    this.totalInvoices = 0,
    this.draftInvoices = 0,
    this.sentInvoices = 0,
    this.paidInvoices = 0,
    this.overdueInvoices = 0,
    this.collectionRate = 0,
    this.revenueChart = const [],
    this.recentInvoices = const [],
  });

  factory DashboardStats.fromJson(Map<String, dynamic> json) {
    return DashboardStats(
      totalRevenue: (json['total_revenue'] ?? json['totalRevenue'] ?? 0).toDouble(),
      monthlyRevenue: (json['monthly_revenue'] ?? json['monthlyRevenue'] ?? 0).toDouble(),
      outstandingAmount: (json['outstanding_amount'] ?? json['outstandingAmount'] ?? 0).toDouble(),
      overdueAmount: (json['overdue_amount'] ?? json['overdueAmount'] ?? 0).toDouble(),
      totalClients: json['total_clients'] as int? ?? json['totalClients'] as int? ?? 0,
      activeClients: json['active_clients'] as int? ?? json['activeClients'] as int? ?? 0,
      totalInvoices: json['total_invoices'] as int? ?? json['totalInvoices'] as int? ?? 0,
      draftInvoices: json['draft_invoices'] as int? ?? json['draftInvoices'] as int? ?? 0,
      sentInvoices: json['sent_invoices'] as int? ?? json['sentInvoices'] as int? ?? 0,
      paidInvoices: json['paid_invoices'] as int? ?? json['paidInvoices'] as int? ?? 0,
      overdueInvoices: json['overdue_invoices'] as int? ?? json['overdueInvoices'] as int? ?? 0,
      collectionRate: (json['collection_rate'] ?? json['collectionRate'] ?? 0).toDouble(),
      revenueChart: json['revenue_chart'] != null
          ? (json['revenue_chart'] as List).map((e) => RevenueDataPoint.fromJson(e as Map<String, dynamic>)).toList()
          : json['revenueChart'] != null
              ? (json['revenueChart'] as List).map((e) => RevenueDataPoint.fromJson(e as Map<String, dynamic>)).toList()
              : [],
      recentInvoices: json['recent_invoices'] != null
          ? (json['recent_invoices'] as List).map((e) => RecentInvoice.fromJson(e as Map<String, dynamic>)).toList()
          : json['recentInvoices'] != null
              ? (json['recentInvoices'] as List).map((e) => RecentInvoice.fromJson(e as Map<String, dynamic>)).toList()
              : [],
    );
  }
}
