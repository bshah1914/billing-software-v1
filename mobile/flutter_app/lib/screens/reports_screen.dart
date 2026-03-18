import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../models/dashboard_stats.dart';
import '../services/dashboard_service.dart';
import '../utils/api_client.dart';
import '../utils/constants.dart';
import '../widgets/loading_shimmer.dart';
import '../widgets/revenue_chart.dart';
import '../widgets/stats_card.dart';

class ReportsScreen extends StatefulWidget {
  const ReportsScreen({super.key});

  @override
  State<ReportsScreen> createState() => _ReportsScreenState();
}

class _ReportsScreenState extends State<ReportsScreen> with SingleTickerProviderStateMixin {
  late TabController _tabController;
  final DashboardService _dashboardService = DashboardService();

  Map<String, dynamic>? _revenueReport;
  Map<String, dynamic>? _outstandingReport;
  Map<String, dynamic>? _clientsReport;
  bool _isLoading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 3, vsync: this);
    _tabController.addListener(() {
      if (!_tabController.indexIsChanging) {
        _loadReport();
      }
    });
    _loadReport();
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  String get _currentReportType {
    switch (_tabController.index) {
      case 0:
        return 'revenue';
      case 1:
        return 'outstanding';
      case 2:
        return 'clients';
      default:
        return 'revenue';
    }
  }

  Future<void> _loadReport() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      final response = await _dashboardService.getReportsSummary(
        type: _currentReportType,
      );
      if (!mounted) return;
      setState(() {
        switch (_tabController.index) {
          case 0:
            _revenueReport = response;
            break;
          case 1:
            _outstandingReport = response;
            break;
          case 2:
            _clientsReport = response;
            break;
        }
        _isLoading = false;
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.message;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'Failed to load report';
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Reports', style: AppTextStyles.headlineSmall),
        bottom: TabBar(
          controller: _tabController,
          tabs: const [
            Tab(text: 'Revenue'),
            Tab(text: 'Outstanding'),
            Tab(text: 'Clients'),
          ],
          labelColor: AppColors.primary,
          unselectedLabelColor: AppColors.textSecondary,
          indicatorColor: AppColors.primary,
        ),
      ),
      body: TabBarView(
        controller: _tabController,
        children: [
          _buildRevenueTab(),
          _buildOutstandingTab(),
          _buildClientsTab(),
        ],
      ),
    );
  }

  Widget _buildRevenueTab() {
    if (_isLoading && _revenueReport == null) {
      return const SingleChildScrollView(
        child: Column(
          children: [
            SizedBox(height: 16),
            LoadingShimmer.stats(itemCount: 2),
            SizedBox(height: 16),
            LoadingShimmer.chart(),
          ],
        ),
      );
    }

    final data = _revenueReport ?? {};
    final currencyFormat = NumberFormat.currency(symbol: '\$', decimalDigits: 2);
    final chartData = (data['chart'] as List?)
            ?.map((e) => RevenueDataPoint.fromJson(e as Map<String, dynamic>))
            .toList() ??
        [];

    return RefreshIndicator(
      onRefresh: _loadReport,
      child: SingleChildScrollView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            Row(
              children: [
                Expanded(
                  child: StatsCard(
                    title: 'Total Revenue',
                    value: currencyFormat.format(data['total_revenue'] ?? 0),
                    icon: Icons.trending_up,
                    iconColor: AppColors.success,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: StatsCard(
                    title: 'This Month',
                    value: currencyFormat.format(data['monthly_revenue'] ?? 0),
                    icon: Icons.calendar_today,
                    iconColor: AppColors.primary,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            RevenueChart(
              data: chartData,
              title: 'Monthly Revenue',
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: StatsCard(
                    title: 'Avg. Invoice',
                    value: currencyFormat.format(data['average_invoice'] ?? 0),
                    icon: Icons.receipt,
                    iconColor: AppColors.info,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: StatsCard(
                    title: 'Collection Rate',
                    value: '${(data['collection_rate'] ?? 0).toStringAsFixed(1)}%',
                    icon: Icons.pie_chart,
                    iconColor: AppColors.secondary,
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildOutstandingTab() {
    if (_isLoading && _outstandingReport == null) {
      return const SingleChildScrollView(
        child: Column(
          children: [
            SizedBox(height: 16),
            LoadingShimmer.stats(itemCount: 4),
          ],
        ),
      );
    }

    final data = _outstandingReport ?? {};
    final currencyFormat = NumberFormat.currency(symbol: '\$', decimalDigits: 2);

    return RefreshIndicator(
      onRefresh: _loadReport,
      child: SingleChildScrollView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            Row(
              children: [
                Expanded(
                  child: StatsCard(
                    title: 'Outstanding',
                    value: currencyFormat.format(data['total_outstanding'] ?? 0),
                    icon: Icons.account_balance_wallet,
                    iconColor: AppColors.warning,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: StatsCard(
                    title: 'Overdue',
                    value: currencyFormat.format(data['total_overdue'] ?? 0),
                    icon: Icons.warning_amber,
                    iconColor: AppColors.error,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: StatsCard(
                    title: 'Sent Invoices',
                    value: '${data['sent_count'] ?? 0}',
                    icon: Icons.send,
                    iconColor: AppColors.info,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: StatsCard(
                    title: 'Overdue Count',
                    value: '${data['overdue_count'] ?? 0}',
                    icon: Icons.schedule,
                    iconColor: AppColors.error,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            // Aging buckets
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppColors.divider),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Aging Report', style: AppTextStyles.titleMedium),
                  const SizedBox(height: 16),
                  _buildAgingRow('Current', currencyFormat.format(data['aging_current'] ?? 0)),
                  _buildAgingRow('1-30 days', currencyFormat.format(data['aging_30'] ?? 0)),
                  _buildAgingRow('31-60 days', currencyFormat.format(data['aging_60'] ?? 0)),
                  _buildAgingRow('61-90 days', currencyFormat.format(data['aging_90'] ?? 0)),
                  _buildAgingRow('90+ days', currencyFormat.format(data['aging_90_plus'] ?? 0),
                      isLast: true),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildClientsTab() {
    if (_isLoading && _clientsReport == null) {
      return const SingleChildScrollView(
        child: Column(
          children: [
            SizedBox(height: 16),
            LoadingShimmer.stats(itemCount: 4),
          ],
        ),
      );
    }

    final data = _clientsReport ?? {};
    final currencyFormat = NumberFormat.currency(symbol: '\$', decimalDigits: 2);

    return RefreshIndicator(
      onRefresh: _loadReport,
      child: SingleChildScrollView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            Row(
              children: [
                Expanded(
                  child: StatsCard(
                    title: 'Total Clients',
                    value: '${data['total_clients'] ?? 0}',
                    icon: Icons.people,
                    iconColor: AppColors.primary,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: StatsCard(
                    title: 'Active Clients',
                    value: '${data['active_clients'] ?? 0}',
                    icon: Icons.person,
                    iconColor: AppColors.success,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: StatsCard(
                    title: 'Avg. Revenue',
                    value: currencyFormat.format(data['avg_revenue_per_client'] ?? 0),
                    icon: Icons.bar_chart,
                    iconColor: AppColors.info,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: StatsCard(
                    title: 'New This Month',
                    value: '${data['new_clients_this_month'] ?? 0}',
                    icon: Icons.person_add,
                    iconColor: AppColors.secondary,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            // Top clients
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppColors.divider),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Top Clients by Revenue', style: AppTextStyles.titleMedium),
                  const SizedBox(height: 16),
                  if (data['top_clients'] != null)
                    ...(data['top_clients'] as List).map((client) {
                      final c = client as Map<String, dynamic>;
                      return Padding(
                        padding: const EdgeInsets.only(bottom: 12),
                        child: Row(
                          children: [
                            CircleAvatar(
                              radius: 18,
                              backgroundColor: AppColors.primary.withValues(alpha: 0.1),
                              child: Text(
                                (c['name'] as String? ?? '?')[0].toUpperCase(),
                                style: AppTextStyles.labelLarge.copyWith(color: AppColors.primary),
                              ),
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: Text(
                                c['name'] as String? ?? 'Unknown',
                                style: AppTextStyles.titleSmall,
                              ),
                            ),
                            Text(
                              currencyFormat.format(c['revenue'] ?? 0),
                              style: AppTextStyles.titleSmall.copyWith(fontWeight: FontWeight.w700),
                            ),
                          ],
                        ),
                      );
                    })
                  else
                    Text(
                      'No client data available',
                      style: AppTextStyles.bodyMedium.copyWith(color: AppColors.textHint),
                    ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildAgingRow(String label, String value, {bool isLast = false}) {
    return Padding(
      padding: EdgeInsets.only(bottom: isLast ? 0 : 12),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: AppTextStyles.bodyMedium),
          Text(value, style: AppTextStyles.titleSmall.copyWith(fontWeight: FontWeight.w600)),
        ],
      ),
    );
  }
}
