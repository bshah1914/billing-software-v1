import 'package:flutter/material.dart';
import '../models/invoice.dart';
import '../services/invoice_service.dart';
import '../utils/api_client.dart';
import '../utils/constants.dart';
import '../widgets/empty_state.dart';
import '../widgets/invoice_card.dart';
import '../widgets/loading_shimmer.dart';
import 'invoice_detail_screen.dart';
import 'invoice_form_screen.dart';

class InvoicesScreen extends StatefulWidget {
  const InvoicesScreen({super.key});

  @override
  State<InvoicesScreen> createState() => _InvoicesScreenState();
}

class _InvoicesScreenState extends State<InvoicesScreen> {
  final InvoiceService _invoiceService = InvoiceService();
  final TextEditingController _searchController = TextEditingController();
  final ScrollController _scrollController = ScrollController();

  List<Invoice> _invoices = [];
  bool _isLoading = true;
  bool _isLoadingMore = false;
  String? _error;
  String _selectedFilter = 'all';
  int _currentPage = 1;
  bool _hasMore = true;

  final List<Map<String, String>> _filters = [
    {'key': 'all', 'label': 'All'},
    {'key': 'draft', 'label': 'Draft'},
    {'key': 'sent', 'label': 'Sent'},
    {'key': 'paid', 'label': 'Paid'},
    {'key': 'overdue', 'label': 'Overdue'},
  ];

  @override
  void initState() {
    super.initState();
    _loadInvoices();
    _scrollController.addListener(_onScroll);
  }

  @override
  void dispose() {
    _searchController.dispose();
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

  Future<void> _loadInvoices() async {
    setState(() {
      _isLoading = true;
      _error = null;
      _currentPage = 1;
    });

    try {
      final invoices = await _invoiceService.getInvoices(
        status: _selectedFilter == 'all' ? null : _selectedFilter,
        search: _searchController.text.isNotEmpty ? _searchController.text : null,
        page: 1,
      );
      if (!mounted) return;
      setState(() {
        _invoices = invoices;
        _isLoading = false;
        _hasMore = invoices.length >= 20;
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
        _error = 'Failed to load invoices';
        _isLoading = false;
      });
    }
  }

  Future<void> _loadMore() async {
    if (_isLoadingMore || !_hasMore) return;

    setState(() => _isLoadingMore = true);

    try {
      final invoices = await _invoiceService.getInvoices(
        status: _selectedFilter == 'all' ? null : _selectedFilter,
        search: _searchController.text.isNotEmpty ? _searchController.text : null,
        page: _currentPage + 1,
      );
      if (!mounted) return;
      setState(() {
        _invoices.addAll(invoices);
        _currentPage++;
        _isLoadingMore = false;
        _hasMore = invoices.length >= 20;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _isLoadingMore = false);
    }
  }

  void _onFilterChanged(String filter) {
    if (_selectedFilter == filter) return;
    setState(() => _selectedFilter = filter);
    _loadInvoices();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Invoices', style: AppTextStyles.headlineSmall),
      ),
      body: Column(
        children: [
          // Search bar
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
            child: TextField(
              controller: _searchController,
              decoration: InputDecoration(
                hintText: 'Search invoices...',
                prefixIcon: const Icon(Icons.search),
                suffixIcon: _searchController.text.isNotEmpty
                    ? IconButton(
                        icon: const Icon(Icons.clear),
                        onPressed: () {
                          _searchController.clear();
                          _loadInvoices();
                        },
                      )
                    : null,
              ),
              onSubmitted: (_) => _loadInvoices(),
              onChanged: (value) {
                setState(() {});
              },
            ),
          ),
          // Filter chips
          SizedBox(
            height: 44,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 16),
              itemCount: _filters.length,
              separatorBuilder: (_, __) => const SizedBox(width: 8),
              itemBuilder: (context, index) {
                final filter = _filters[index];
                final isSelected = _selectedFilter == filter['key'];
                return FilterChip(
                  label: Text(filter['label']!),
                  selected: isSelected,
                  onSelected: (_) => _onFilterChanged(filter['key']!),
                  selectedColor: AppColors.primary.withValues(alpha: 0.15),
                  checkmarkColor: AppColors.primary,
                  labelStyle: AppTextStyles.bodySmall.copyWith(
                    color: isSelected ? AppColors.primary : AppColors.textSecondary,
                    fontWeight: isSelected ? FontWeight.w600 : FontWeight.w400,
                  ),
                );
              },
            ),
          ),
          const SizedBox(height: 8),
          // Invoice list
          Expanded(child: _buildList()),
        ],
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () async {
          final result = await Navigator.of(context).push(
            MaterialPageRoute(builder: (_) => const InvoiceFormScreen()),
          );
          if (result == true) _loadInvoices();
        },
        child: const Icon(Icons.add),
      ),
    );
  }

  Widget _buildList() {
    if (_isLoading) {
      return const LoadingShimmer.card();
    }

    if (_error != null && _invoices.isEmpty) {
      return EmptyState(
        icon: Icons.error_outline,
        title: 'Failed to load',
        message: _error,
        actionLabel: 'Retry',
        onAction: _loadInvoices,
      );
    }

    if (_invoices.isEmpty) {
      return EmptyState(
        icon: Icons.receipt_long_outlined,
        title: 'No invoices found',
        message: _selectedFilter != 'all'
            ? 'No ${_selectedFilter} invoices'
            : 'Create your first invoice to get started',
        actionLabel: 'Create Invoice',
        onAction: () async {
          final result = await Navigator.of(context).push(
            MaterialPageRoute(builder: (_) => const InvoiceFormScreen()),
          );
          if (result == true) _loadInvoices();
        },
      );
    }

    return RefreshIndicator(
      onRefresh: _loadInvoices,
      child: ListView.builder(
        controller: _scrollController,
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.only(bottom: 80),
        itemCount: _invoices.length + (_isLoadingMore ? 1 : 0),
        itemBuilder: (context, index) {
          if (index == _invoices.length) {
            return const Padding(
              padding: EdgeInsets.all(16),
              child: Center(child: CircularProgressIndicator()),
            );
          }
          return InvoiceCard(
            invoice: _invoices[index],
            onTap: () async {
              final result = await Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => InvoiceDetailScreen(
                    invoiceId: _invoices[index].id,
                  ),
                ),
              );
              if (result == true) _loadInvoices();
            },
          );
        },
      ),
    );
  }
}
