import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../models/invoice.dart';
import '../models/payment.dart';
import '../services/invoice_service.dart';
import '../services/payment_service.dart';
import '../utils/api_client.dart';
import '../utils/constants.dart';
import '../widgets/loading_shimmer.dart';
import '../widgets/payment_card.dart';
import 'invoice_form_screen.dart';
import 'payment_form_screen.dart';

class InvoiceDetailScreen extends StatefulWidget {
  final int invoiceId;

  const InvoiceDetailScreen({super.key, required this.invoiceId});

  @override
  State<InvoiceDetailScreen> createState() => _InvoiceDetailScreenState();
}

class _InvoiceDetailScreenState extends State<InvoiceDetailScreen> {
  final InvoiceService _invoiceService = InvoiceService();
  final PaymentService _paymentService = PaymentService();

  Invoice? _invoice;
  List<Payment> _payments = [];
  bool _isLoading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  Future<void> _loadData() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      final results = await Future.wait([
        _invoiceService.getInvoice(widget.invoiceId),
        _paymentService.getPayments(invoiceId: widget.invoiceId),
      ]);
      if (!mounted) return;
      setState(() {
        _invoice = results[0] as Invoice;
        _payments = results[1] as List<Payment>;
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
        _error = 'Failed to load invoice';
        _isLoading = false;
      });
    }
  }

  Color _statusColor(InvoiceStatus status) {
    switch (status) {
      case InvoiceStatus.draft:
        return AppColors.statusDraft;
      case InvoiceStatus.sent:
        return AppColors.statusSent;
      case InvoiceStatus.paid:
        return AppColors.statusPaid;
      case InvoiceStatus.overdue:
        return AppColors.statusOverdue;
      case InvoiceStatus.partiallyPaid:
        return AppColors.statusPartial;
      case InvoiceStatus.cancelled:
        return AppColors.statusCancelled;
    }
  }

  Future<void> _sendInvoice() async {
    try {
      final invoice = await _invoiceService.sendInvoice(widget.invoiceId);
      if (!mounted) return;
      setState(() => _invoice = invoice);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Invoice sent successfully'),
          backgroundColor: AppColors.success,
        ),
      );
    } on ApiException catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.message), backgroundColor: AppColors.error),
      );
    }
  }

  Future<void> _downloadPdf() async {
    try {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Downloading PDF...')),
      );
      await _invoiceService.downloadPdf(widget.invoiceId);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('PDF downloaded'),
          backgroundColor: AppColors.success,
        ),
      );
    } on ApiException catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.message), backgroundColor: AppColors.error),
      );
    }
  }

  Future<void> _deleteInvoice() async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Delete Invoice'),
        content: const Text('Are you sure you want to delete this invoice? This action cannot be undone.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: TextButton.styleFrom(foregroundColor: AppColors.error),
            child: const Text('Delete'),
          ),
        ],
      ),
    );

    if (confirm != true) return;

    try {
      await _invoiceService.deleteInvoice(widget.invoiceId);
      if (!mounted) return;
      Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.message), backgroundColor: AppColors.error),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final currencyFormat = NumberFormat.currency(symbol: '\$', decimalDigits: 2);
    final dateFormat = DateFormat('MMM dd, yyyy');

    return Scaffold(
      appBar: AppBar(
        title: Text(
          _invoice?.invoiceNumber ?? 'Invoice',
          style: AppTextStyles.headlineSmall,
        ),
        actions: [
          if (_invoice != null)
            PopupMenuButton<String>(
              onSelected: (value) async {
                switch (value) {
                  case 'edit':
                    final result = await Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => InvoiceFormScreen(invoice: _invoice),
                      ),
                    );
                    if (result == true) _loadData();
                    break;
                  case 'send':
                    _sendInvoice();
                    break;
                  case 'download':
                    _downloadPdf();
                    break;
                  case 'delete':
                    _deleteInvoice();
                    break;
                }
              },
              itemBuilder: (_) => [
                if (_invoice!.isDraft)
                  const PopupMenuItem(value: 'edit', child: ListTile(leading: Icon(Icons.edit), title: Text('Edit'), dense: true)),
                if (_invoice!.isDraft || _invoice!.isSent)
                  const PopupMenuItem(value: 'send', child: ListTile(leading: Icon(Icons.send), title: Text('Send'), dense: true)),
                const PopupMenuItem(value: 'download', child: ListTile(leading: Icon(Icons.download), title: Text('Download PDF'), dense: true)),
                if (_invoice!.isDraft)
                  const PopupMenuItem(value: 'delete', child: ListTile(leading: Icon(Icons.delete, color: AppColors.error), title: Text('Delete', style: TextStyle(color: AppColors.error)), dense: true)),
              ],
            ),
        ],
      ),
      body: _buildBody(currencyFormat, dateFormat),
      floatingActionButton: _invoice != null && !_invoice!.isPaid && !_invoice!.isCancelled
          ? FloatingActionButton.extended(
              onPressed: () async {
                final result = await Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => PaymentFormScreen(invoice: _invoice),
                  ),
                );
                if (result == true) _loadData();
              },
              icon: const Icon(Icons.payment),
              label: const Text('Record Payment'),
            )
          : null,
    );
  }

  Widget _buildBody(NumberFormat currencyFormat, DateFormat dateFormat) {
    if (_isLoading) {
      return const LoadingShimmer.card(itemCount: 3);
    }

    if (_error != null || _invoice == null) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(Icons.error_outline, size: 48, color: AppColors.error),
            const SizedBox(height: 16),
            Text(_error ?? 'Invoice not found', style: AppTextStyles.bodyMedium),
            const SizedBox(height: 16),
            ElevatedButton(onPressed: _loadData, child: const Text('Retry')),
          ],
        ),
      );
    }

    final invoice = _invoice!;

    return RefreshIndicator(
      onRefresh: _loadData,
      child: SingleChildScrollView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Status & Amount card
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppColors.divider),
              ),
              child: Column(
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                    decoration: BoxDecoration(
                      color: _statusColor(invoice.status).withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(16),
                    ),
                    child: Text(
                      invoice.status.displayName,
                      style: AppTextStyles.labelLarge.copyWith(
                        color: _statusColor(invoice.status),
                      ),
                    ),
                  ),
                  const SizedBox(height: 16),
                  Text(
                    currencyFormat.format(invoice.totalAmount),
                    style: AppTextStyles.headlineLarge.copyWith(fontSize: 36),
                  ),
                  if (invoice.balanceDue > 0 && invoice.balanceDue != invoice.totalAmount) ...[
                    const SizedBox(height: 8),
                    Text(
                      'Balance due: ${currencyFormat.format(invoice.balanceDue)}',
                      style: AppTextStyles.bodyMedium.copyWith(color: AppColors.warning),
                    ),
                  ],
                  const SizedBox(height: 16),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      _buildInfoChip(Icons.calendar_today_outlined, 'Issued ${dateFormat.format(invoice.issueDate)}'),
                      const SizedBox(width: 16),
                      _buildInfoChip(
                        Icons.event_outlined,
                        'Due ${dateFormat.format(invoice.dueDate)}',
                        isWarning: invoice.isPastDue,
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            // Client info
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppColors.divider),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Bill To', style: AppTextStyles.labelLarge),
                  const SizedBox(height: 8),
                  Text(
                    invoice.clientName ?? 'Unknown Client',
                    style: AppTextStyles.titleMedium,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            // Line items
            Text('Line Items', style: AppTextStyles.titleLarge),
            const SizedBox(height: 8),
            ...invoice.items.map((item) => _buildLineItem(item, currencyFormat)),
            const SizedBox(height: 12),
            // Totals
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppColors.divider),
              ),
              child: Column(
                children: [
                  _buildTotalRow('Subtotal', currencyFormat.format(invoice.subtotal)),
                  const SizedBox(height: 8),
                  _buildTotalRow('Tax', currencyFormat.format(invoice.taxTotal)),
                  if (invoice.discountAmount > 0) ...[
                    const SizedBox(height: 8),
                    _buildTotalRow('Discount', '- ${currencyFormat.format(invoice.discountAmount)}'),
                  ],
                  const SizedBox(height: 8),
                  const Divider(),
                  const SizedBox(height: 8),
                  _buildTotalRow('Total', currencyFormat.format(invoice.totalAmount), isBold: true),
                  if (invoice.paidAmount > 0) ...[
                    const SizedBox(height: 8),
                    _buildTotalRow('Paid', currencyFormat.format(invoice.paidAmount),
                        color: AppColors.success),
                    const SizedBox(height: 8),
                    _buildTotalRow('Balance Due', currencyFormat.format(invoice.balanceDue),
                        isBold: true, color: AppColors.warning),
                  ],
                ],
              ),
            ),
            if (invoice.notes != null && invoice.notes!.isNotEmpty) ...[
              const SizedBox(height: 16),
              Text('Notes', style: AppTextStyles.labelLarge),
              const SizedBox(height: 8),
              Text(invoice.notes!, style: AppTextStyles.bodyMedium),
            ],
            if (invoice.terms != null && invoice.terms!.isNotEmpty) ...[
              const SizedBox(height: 16),
              Text('Terms & Conditions', style: AppTextStyles.labelLarge),
              const SizedBox(height: 8),
              Text(invoice.terms!, style: AppTextStyles.bodyMedium),
            ],
            // Payments section
            if (_payments.isNotEmpty) ...[
              const SizedBox(height: 24),
              Text('Payment History', style: AppTextStyles.titleLarge),
              const SizedBox(height: 8),
              ..._payments.map((payment) => PaymentCard(payment: payment)),
            ],
            const SizedBox(height: 80),
          ],
        ),
      ),
    );
  }

  Widget _buildInfoChip(IconData icon, String text, {bool isWarning = false}) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 14, color: isWarning ? AppColors.error : AppColors.textHint),
        const SizedBox(width: 4),
        Text(
          text,
          style: AppTextStyles.caption.copyWith(
            color: isWarning ? AppColors.error : null,
          ),
        ),
      ],
    );
  }

  Widget _buildLineItem(InvoiceItem item, NumberFormat currencyFormat) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: AppColors.divider),
      ),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(item.description, style: AppTextStyles.titleSmall),
                const SizedBox(height: 4),
                Text(
                  '${item.quantity} x ${currencyFormat.format(item.unitPrice)}${item.taxRate > 0 ? ' + ${item.taxRate}% tax' : ''}',
                  style: AppTextStyles.caption,
                ),
              ],
            ),
          ),
          Text(
            currencyFormat.format(item.totalAmount),
            style: AppTextStyles.titleSmall.copyWith(fontWeight: FontWeight.w700),
          ),
        ],
      ),
    );
  }

  Widget _buildTotalRow(String label, String value, {bool isBold = false, Color? color}) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(label, style: isBold ? AppTextStyles.titleMedium : AppTextStyles.bodyMedium),
        Text(
          value,
          style: (isBold ? AppTextStyles.titleMedium : AppTextStyles.bodyMedium).copyWith(
            fontWeight: isBold ? FontWeight.w700 : null,
            color: color,
          ),
        ),
      ],
    );
  }
}
