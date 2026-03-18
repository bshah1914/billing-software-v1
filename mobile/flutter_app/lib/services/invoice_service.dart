import '../models/invoice.dart';
import '../utils/api_client.dart';

class InvoiceService {
  final ApiClient _api = ApiClient();

  Future<List<Invoice>> getInvoices({
    String? status,
    String? search,
    int page = 1,
    int limit = 20,
    String? sortBy,
    String? sortOrder,
  }) async {
    final params = <String, String>{
      'page': page.toString(),
      'limit': limit.toString(),
    };
    if (status != null && status.isNotEmpty && status != 'all') {
      params['status'] = status;
    }
    if (search != null && search.isNotEmpty) {
      params['search'] = search;
    }
    if (sortBy != null) params['sort_by'] = sortBy;
    if (sortOrder != null) params['sort_order'] = sortOrder;

    final response = await _api.get('/invoices', queryParams: params);
    final items = response['invoices'] ?? response['data'] ?? response['items'] ?? [];
    return (items as List).map((e) => Invoice.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<Invoice> getInvoice(int id) async {
    final response = await _api.get('/invoices/$id');
    return Invoice.fromJson(response['invoice'] ?? response);
  }

  Future<Invoice> createInvoice({
    required int clientId,
    required DateTime issueDate,
    required DateTime dueDate,
    required List<Map<String, dynamic>> items,
    String? notes,
    String? terms,
    double? discountAmount,
    String currency = 'USD',
  }) async {
    final response = await _api.post('/invoices', body: {
      'client_id': clientId,
      'issue_date': issueDate.toIso8601String().split('T')[0],
      'due_date': dueDate.toIso8601String().split('T')[0],
      'items': items,
      'currency': currency,
      if (notes != null) 'notes': notes,
      if (terms != null) 'terms': terms,
      if (discountAmount != null) 'discount_amount': discountAmount,
    });
    return Invoice.fromJson(response['invoice'] ?? response);
  }

  Future<Invoice> updateInvoice(
    int id, {
    int? clientId,
    DateTime? issueDate,
    DateTime? dueDate,
    List<Map<String, dynamic>>? items,
    String? notes,
    String? terms,
    double? discountAmount,
  }) async {
    final body = <String, dynamic>{};
    if (clientId != null) body['client_id'] = clientId;
    if (issueDate != null) body['issue_date'] = issueDate.toIso8601String().split('T')[0];
    if (dueDate != null) body['due_date'] = dueDate.toIso8601String().split('T')[0];
    if (items != null) body['items'] = items;
    if (notes != null) body['notes'] = notes;
    if (terms != null) body['terms'] = terms;
    if (discountAmount != null) body['discount_amount'] = discountAmount;

    final response = await _api.put('/invoices/$id', body: body);
    return Invoice.fromJson(response['invoice'] ?? response);
  }

  Future<void> deleteInvoice(int id) async {
    await _api.delete('/invoices/$id');
  }

  Future<Invoice> sendInvoice(int id) async {
    final response = await _api.post('/invoices/$id/send');
    return Invoice.fromJson(response['invoice'] ?? response);
  }

  Future<Invoice> markAsPaid(int id) async {
    final response = await _api.post('/invoices/$id/mark-paid');
    return Invoice.fromJson(response['invoice'] ?? response);
  }

  Future<Invoice> markAsSent(int id) async {
    final response = await _api.post('/invoices/$id/mark-sent');
    return Invoice.fromJson(response['invoice'] ?? response);
  }

  Future<List<int>> downloadPdf(int id) async {
    return _api.getBytes('/invoices/$id/pdf');
  }

  Future<Invoice> duplicateInvoice(int id) async {
    final response = await _api.post('/invoices/$id/duplicate');
    return Invoice.fromJson(response['invoice'] ?? response);
  }
}
