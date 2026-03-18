import '../models/dashboard_stats.dart';
import '../utils/api_client.dart';

class DashboardService {
  final ApiClient _api = ApiClient();

  Future<DashboardStats> getDashboardStats({
    String? period,
    String? startDate,
    String? endDate,
  }) async {
    final params = <String, String>{};
    if (period != null) params['period'] = period;
    if (startDate != null) params['start_date'] = startDate;
    if (endDate != null) params['end_date'] = endDate;

    final response = await _api.get('/dashboard', queryParams: params.isNotEmpty ? params : null);
    return DashboardStats.fromJson(response['stats'] ?? response['data'] ?? response);
  }

  Future<List<RevenueDataPoint>> getRevenueChart({
    String period = '12months',
  }) async {
    final response = await _api.get(
      '/dashboard/revenue-chart',
      queryParams: {'period': period},
    );
    final data = response['data'] ?? response['chart'] ?? [];
    return (data as List).map((e) => RevenueDataPoint.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<Map<String, dynamic>> getReportsSummary({
    required String type,
    String? startDate,
    String? endDate,
  }) async {
    final params = <String, String>{'type': type};
    if (startDate != null) params['start_date'] = startDate;
    if (endDate != null) params['end_date'] = endDate;

    final response = await _api.get('/dashboard/reports', queryParams: params);
    return response;
  }
}
