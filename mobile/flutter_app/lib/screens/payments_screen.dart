import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../models/payment.dart';
import '../services/payment_service.dart';
import '../utils/api_client.dart';
import '../utils/constants.dart';
import '../widgets/empty_state.dart';
import '../widgets/loading_shimmer.dart';
import '../widgets/payment_card.dart';
import 'payment_form_screen.dart';

class PaymentsScreen extends StatefulWidget {
  const PaymentsScreen({super.key});

  @override
  State<PaymentsScreen> createState() => _PaymentsScreenState();
}

class _PaymentsScreenState extends State<PaymentsScreen> {
  final PaymentService _paymentService = PaymentService();
  final ScrollController _scrollController = ScrollController();

  List<Payment> _payments = [];
  bool _isLoading = true;
  bool _isLoadingMore = false;
  String? _error;
  int _currentPage = 1;
  bool _hasMore = true;

  DateTimeRange? _dateRange;

  @override
  void initState() {
    super.initState();
    _loadPayments();
    _scrollController.addListener(_onScroll);
  }

  @override
  void dispose() {
    _scrollController.dispose();
    super.dispose();
  }

  void _onScroll() {
    if (_scrollController.position.pixels >=
            _scrollController.position.maxScrollExtent - 200 &&
        !_isLoadingMore &&
        _hasMore) {
      _loadMore();
    }
  }

  Future<void> _loadPayments() async {
    setState(() {
      _isLoading = true;
      _error = null;
      _currentPage = 1;
    });

    try {
      final payments = await _paymentService.getPayments(
        startDate: _dateRange?.start.toIso8601String().split('T')[0],
        endDate: _dateRange?.end.toIso8601String().split('T')[0],
        page: 1,
      );
      if (!mounted) return;
      setState(() {
        _payments = payments;
        _isLoading = false;
        _hasMore = payments.length >= 20;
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
        _error = 'Failed to load payments';
        _isLoading = false;
      });
    }
  }

  Future<void> _loadMore() async {
    if (_isLoadingMore || !_hasMore) return;
    setState(() => _isLoadingMore = true);

    try {
      final payments = await _paymentService.getPayments(
        startDate: _dateRange?.start.toIso8601String().split('T')[0],
        endDate: _dateRange?.end.toIso8601String().split('T')[0],
        page: _currentPage + 1,
      );
      if (!mounted) return;
      setState(() {
        _payments.addAll(payments);
        _currentPage++;
        _isLoadingMore = false;
        _hasMore = payments.length >= 20;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _isLoadingMore = false);
    }
  }

  Future<void> _pickDateRange() async {
    final range = await showDateRangePicker(
      context: context,
      firstDate: DateTime(2020),
      lastDate: DateTime.now().add(const Duration(days: 365)),
      initialDateRange: _dateRange,
    );
    if (range != null) {
      setState(() => _dateRange = range);
      _loadPayments();
    }
  }

  @override
  Widget build(BuildContext context) {
    final dateFormat = DateFormat('MMM dd');

    return Scaffold(
      appBar: AppBar(
        title: Text('Payments', style: AppTextStyles.headlineSmall),
        actions: [
          if (_dateRange != null)
            TextButton(
              onPressed: () {
                setState(() => _dateRange = null);
                _loadPayments();
              },
              child: const Text('Clear'),
            ),
          IconButton(
            icon: const Icon(Icons.date_range),
            onPressed: _pickDateRange,
          ),
        ],
      ),
      body: Column(
        children: [
          if (_dateRange != null)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                decoration: BoxDecoration(
                  color: AppColors.primary.withValues(alpha: 0.08),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Row(
                  children: [
                    const Icon(Icons.filter_list, size: 16, color: AppColors.primary),
                    const SizedBox(width: 8),
                    Text(
                      '${dateFormat.format(_dateRange!.start)} - ${dateFormat.format(_dateRange!.end)}',
                      style: AppTextStyles.bodySmall.copyWith(color: AppColors.primary),
                    ),
                  ],
                ),
              ),
            ),
          Expanded(child: _buildList()),
        ],
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () async {
          final result = await Navigator.of(context).push(
            MaterialPageRoute(builder: (_) => const PaymentFormScreen()),
          );
          if (result == true) _loadPayments();
        },
        child: const Icon(Icons.add),
      ),
    );
  }

  Widget _buildList() {
    if (_isLoading) {
      return const LoadingShimmer(itemCount: 6);
    }

    if (_error != null && _payments.isEmpty) {
      return EmptyState(
        icon: Icons.error_outline,
        title: 'Failed to load',
        message: _error,
        actionLabel: 'Retry',
        onAction: _loadPayments,
      );
    }

    if (_payments.isEmpty) {
      return const EmptyState(
        icon: Icons.payments_outlined,
        title: 'No payments found',
        message: 'Payments will appear here when recorded',
      );
    }

    return RefreshIndicator(
      onRefresh: _loadPayments,
      child: ListView.builder(
        controller: _scrollController,
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.only(bottom: 80),
        itemCount: _payments.length + (_isLoadingMore ? 1 : 0),
        itemBuilder: (context, index) {
          if (index == _payments.length) {
            return const Padding(
              padding: EdgeInsets.all(16),
              child: Center(child: CircularProgressIndicator()),
            );
          }
          return PaymentCard(payment: _payments[index]);
        },
      ),
    );
  }
}
