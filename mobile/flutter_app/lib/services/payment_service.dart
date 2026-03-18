import '../models/payment.dart';
import '../utils/api_client.dart';

class PaymentService {
  final ApiClient _api = ApiClient();

  Future<List<Payment>> getPayments({
    int? invoiceId,
    String? startDate,
    String? endDate,
    String? method,
    int page = 1,
    int limit = 20,
  }) async {
    final params = <String, String>{
      'page': page.toString(),
      'limit': limit.toString(),
    };
    if (invoiceId != null) params['invoice_id'] = invoiceId.toString();
    if (startDate != null) params['start_date'] = startDate;
    if (endDate != null) params['end_date'] = endDate;
    if (method != null) params['method'] = method;

    final response = await _api.get('/payments', queryParams: params);
    final items = response['payments'] ?? response['data'] ?? response['items'] ?? [];
    return (items as List).map((e) => Payment.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<Payment> getPayment(int id) async {
    final response = await _api.get('/payments/$id');
    return Payment.fromJson(response['payment'] ?? response);
  }

  Future<Payment> createPayment({
    required int invoiceId,
    required double amount,
    required PaymentMethod method,
    required DateTime paymentDate,
    String? referenceNumber,
    String? notes,
    String? transactionId,
    String currency = 'USD',
  }) async {
    final response = await _api.post('/payments', body: {
      'invoice_id': invoiceId,
      'amount': amount,
      'method': method.name,
      'payment_date': paymentDate.toIso8601String().split('T')[0],
      'currency': currency,
      if (referenceNumber != null) 'reference_number': referenceNumber,
      if (notes != null) 'notes': notes,
      if (transactionId != null) 'transaction_id': transactionId,
    });
    return Payment.fromJson(response['payment'] ?? response);
  }

  Future<Payment> updatePayment(
    int id, {
    double? amount,
    PaymentMethod? method,
    DateTime? paymentDate,
    String? referenceNumber,
    String? notes,
  }) async {
    final body = <String, dynamic>{};
    if (amount != null) body['amount'] = amount;
    if (method != null) body['method'] = method.name;
    if (paymentDate != null) body['payment_date'] = paymentDate.toIso8601String().split('T')[0];
    if (referenceNumber != null) body['reference_number'] = referenceNumber;
    if (notes != null) body['notes'] = notes;

    final response = await _api.put('/payments/$id', body: body);
    return Payment.fromJson(response['payment'] ?? response);
  }

  Future<void> deletePayment(int id) async {
    await _api.delete('/payments/$id');
  }
}
