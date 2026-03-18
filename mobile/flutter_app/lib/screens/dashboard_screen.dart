import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';
import '../models/dashboard_stats.dart';
import '../providers/auth_provider.dart';
import '../services/dashboard_service.dart';
import '../utils/api_client.dart';
import '../utils/constants.dart';
import '../widgets/empty_state.dart';
import '../widgets/loading_shimmer.dart';
import '../widgets/revenue_chart.dart';
import '../widgets/stats_card.dart';
import 'invoice_detail_screen.dart';
import 'invoice_form_screen.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  final DashboardService _dashboardService = DashboardService();

  DashboardStats? _stats;
  bool _isLoading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadDashboard();
  }

  Future<void> _loadDashboard() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      final stats = await _dashboardService.getDashboardStats();
      if (!mounted) return;
      setState(() {
        _stats = stats;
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
        _error = 'Failed to load dashboard data';
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AuthProvider>().user;
    final currencyFormat = NumberFormat.currency(symbol: '\$', decimalDigits: 2);

    return Scaffold(
      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Hello, ${user?.fullName.split(' ').first ?? 'there'}',
              style: AppTextStyles.titleLarge,
            ),
            Text(
              DateFormat('EEEE, MMMM d').format(DateTime.now()),
              style: AppTextStyles.caption,
            ),
          ],
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.notifications_outlined),
            onPressed: () {},
          ),
        ],
      ),
      body: _buildBody(currencyFormat),
      floatingActionButton: FloatingActionButton(
        onPressed: () async {
          final result = await Navigator.of(context).push(
            MaterialPageRoute(builder: (_) => const InvoiceFormScreen()),
          );
          if (result == true) _loadDashboard();
        },
        child: const Icon(Icons.add),
      ),
    );
  }

  Widget _buildBody(NumberFormat currencyFormat) {
    if (_error != null && _stats == null) {
      return EmptyState(
        icon: Icons.error_outline,
        title: 'Something went wrong',
        message: _error,
        actionLabel: 'Retry',
        onAction: _loadDashboard,
      );
    }

    return RefreshIndicator(
      onRefresh: _loadDashboard,
      child: SingleChildScrollView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.only(bottom: 80),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const SizedBox(height: 16),
            // Stats Cards
            if (_isLoading && _stats == null)
              const LoadingShimmer.stats()
            else
              _buildStatsGrid(currencyFormat),
            const SizedBox(height: 20),
            // Revenue Chart
            if (_isLoading && _stats == null)
              const Padding(
                padding: EdgeInsets.symmetric(horizontal: 16),
                child: LoadingShimmer.chart(),
              )
            else
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                child: RevenueChart(
                  data: _stats?.revenueChart ?? [],
                  title: 'Revenue Overview',
                ),
              ),
            const SizedBox(height: 20),
            // Recent Invoices
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text('Recent Invoices', style: AppTextStyles.titleLarge),
                  TextButton(
                    onPressed: () {},
                    child: const Text('View All'),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 8),
            if (_isLoading && _stats == null)
              const LoadingShimmer.card(itemCount: 3)
            else
              _buildRecentInvoices(currencyFormat),
          ],
        ),
      ),
    );
  }

  Widget _buildStatsGrid(NumberFormat currencyFormat) {
    final stats = _stats;

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      child: GridView.count(
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        crossAxisCount: 2,
        crossAxisSpacing: 12,
        mainAxisSpacing: 12,
        childAspectRatio: 1.5,
        children: [
          StatsCard(
            title: 'Total Revenue',
            value: currencyFormat.format(stats?.totalRevenue ?? 0),
            icon: Icons.trending_up,
            iconColor: AppColors.success,
          ),
          StatsCard(
            title: 'Outstanding',
            value: currencyFormat.format(stats?.outstandingAmount ?? 0),
            icon: Icons.account_balance_wallet,
            iconColor: AppColors.warning,
          ),
          StatsCard(
            title: 'Total Clients',
            value: '${stats?.totalClients ?? 0}',
            icon: Icons.people,
            iconColor: AppColors.info,
            subtitle: '${stats?.activeClients ?? 0} active',
          ),
          StatsCard(
            title: 'Invoices',
            value: '${stats?.totalInvoices ?? 0}',
            icon: Icons.receipt_long,
            iconColor: AppColors.primary,
            subtitle: '${stats?.overdueInvoices ?? 0} overdue',
          ),
        ],
      ),
    );
  }

  Widget _buildRecentInvoices(NumberFormat currencyFormat) {
    final invoices = _stats?.recentInvoices ?? [];

    if (invoices.isEmpty) {
      return const Padding(
        padding: EdgeInsets.all(32),
        child: EmptyState(
          icon: Icons.receipt_long_outlined,
          title: 'No recent invoices',
          message: 'Create your first invoice to get started',
        ),
      );
    }

    return ListView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      itemCount: invoices.length,
      itemBuilder: (context, index) {
        final invoice = invoices[index];
        return _RecentInvoiceTile(
          invoice: invoice,
          currencyFormat: currencyFormat,
          onTap: () {
            Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => InvoiceDetailScreen(invoiceId: invoice.id),
              ),
            );
          },
        );
      },
    );
  }
}

class _RecentInvoiceTile extends StatelessWidget {
  final RecentInvoice invoice;
  final NumberFormat currencyFormat;
  final VoidCallback? onTap;

  const _RecentInvoiceTile({
    required this.invoice,
    required this.currencyFormat,
    this.onTap,
  });

  Color get _statusColor {
    switch (invoice.status.toLowerCase()) {
      case 'draft':
        return AppColors.statusDraft;
      case 'sent':
        return AppColors.statusSent;
      case 'paid':
        return AppColors.statusPaid;
      case 'overdue':
        return AppColors.statusOverdue;
      default:
        return AppColors.statusDraft;
    }
  }

  @override
  Widget build(BuildContext context) {
    final dateFormat = DateFormat('MMM dd');

    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              Container(
                width: 4,
                height: 40,
                decoration: BoxDecoration(
                  color: _statusColor,
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      invoice.clientName,
                      style: AppTextStyles.titleSmall,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                    const SizedBox(height: 2),
                    Text(
                      '${invoice.invoiceNumber} - Due ${dateFormat.format(invoice.dueDate)}',
                      style: AppTextStyles.caption,
                    ),
                  ],
                ),
              ),
              Text(
                currencyFormat.format(invoice.totalAmount),
                style: AppTextStyles.titleSmall.copyWith(
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
