import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';
import '../models/invoice.dart';
import '../models/payment.dart';
import '../services/invoice_service.dart';
import '../services/payment_service.dart';
import '../utils/api_client.dart';
import '../utils/constants.dart';

class PaymentFormScreen extends StatefulWidget {
  final Invoice? invoice;

  const PaymentFormScreen({super.key, this.invoice});

  @override
  State<PaymentFormScreen> createState() => _PaymentFormScreenState();
}

class _PaymentFormScreenState extends State<PaymentFormScreen> {
  final _formKey = GlobalKey<FormState>();
  final PaymentService _paymentService = PaymentService();
  final InvoiceService _invoiceService = InvoiceService();

  final _amountController = TextEditingController();
  final _referenceController = TextEditingController();
  final _notesController = TextEditingController();

  List<Invoice> _invoices = [];
  Invoice? _selectedInvoice;
  PaymentMethod _selectedMethod = PaymentMethod.bankTransfer;
  DateTime _paymentDate = DateTime.now();
  bool _isLoading = false;
  bool _isSaving = false;

  @override
  void initState() {
    super.initState();
    if (widget.invoice != null) {
      _selectedInvoice = widget.invoice;
      _amountController.text = widget.invoice!.balanceDue.toStringAsFixed(2);
    } else {
      _loadInvoices();
    }
  }

  @override
  void dispose() {
    _amountController.dispose();
    _referenceController.dispose();
    _notesController.dispose();
    super.dispose();
  }

  Future<void> _loadInvoices() async {
    setState(() => _isLoading = true);
    try {
      final invoices = await _invoiceService.getInvoices(
        status: 'sent',
        limit: 100,
      );
      if (!mounted) return;
      setState(() {
        _invoices = invoices;
        _isLoading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _isLoading = false);
    }
  }

  Future<void> _pickDate() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: _paymentDate,
      firstDate: DateTime(2020),
      lastDate: DateTime.now().add(const Duration(days: 30)),
    );
    if (picked != null) {
      setState(() => _paymentDate = picked);
    }
  }

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    if (_selectedInvoice == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Please select an invoice'),
          backgroundColor: AppColors.error,
        ),
      );
      return;
    }

    setState(() => _isSaving = true);

    try {
      await _paymentService.createPayment(
        invoiceId: _selectedInvoice!.id,
        amount: double.parse(_amountController.text),
        method: _selectedMethod,
        paymentDate: _paymentDate,
        referenceNumber: _referenceController.text.isNotEmpty ? _referenceController.text : null,
        notes: _notesController.text.isNotEmpty ? _notesController.text : null,
      );

      if (!mounted) return;
      Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() => _isSaving = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.message), backgroundColor: AppColors.error),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _isSaving = false);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Failed to record payment'),
          backgroundColor: AppColors.error,
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final dateFormat = DateFormat('MMM dd, yyyy');
    final currencyFormat = NumberFormat.currency(symbol: '\$', decimalDigits: 2);

    return Scaffold(
      appBar: AppBar(
        title: Text('Record Payment', style: AppTextStyles.headlineSmall),
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : Form(
              key: _formKey,
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Invoice selection
                    if (widget.invoice != null) ...[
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
                            Text('Invoice', style: AppTextStyles.labelLarge),
                            const SizedBox(height: 8),
                            Text(
                              '${widget.invoice!.invoiceNumber} - ${widget.invoice!.clientName}',
                              style: AppTextStyles.titleMedium,
                            ),
                            const SizedBox(height: 4),
                            Text(
                              'Balance due: ${currencyFormat.format(widget.invoice!.balanceDue)}',
                              style: AppTextStyles.bodySmall.copyWith(color: AppColors.warning),
                            ),
                          ],
                        ),
                      ),
                    ] else ...[
                      Text('Invoice', style: AppTextStyles.labelLarge),
                      const SizedBox(height: 8),
                      DropdownButtonFormField<Invoice>(
                        value: _selectedInvoice,
                        decoration: const InputDecoration(
                          hintText: 'Select an invoice',
                          prefixIcon: Icon(Icons.receipt_long_outlined),
                        ),
                        items: _invoices.map((invoice) {
                          return DropdownMenuItem(
                            value: invoice,
                            child: Text(
                              '${invoice.invoiceNumber} - ${invoice.clientName ?? "Unknown"} (${currencyFormat.format(invoice.balanceDue)})',
                              overflow: TextOverflow.ellipsis,
                            ),
                          );
                        }).toList(),
                        onChanged: (invoice) {
                          setState(() {
                            _selectedInvoice = invoice;
                            if (invoice != null) {
                              _amountController.text = invoice.balanceDue.toStringAsFixed(2);
                            }
                          });
                        },
                        validator: (v) => v == null ? 'Please select an invoice' : null,
                      ),
                    ],
                    const SizedBox(height: 20),
                    // Amount
                    Text('Amount', style: AppTextStyles.labelLarge),
                    const SizedBox(height: 8),
                    TextFormField(
                      controller: _amountController,
                      keyboardType: const TextInputType.numberWithOptions(decimal: true),
                      decoration: const InputDecoration(
                        prefixText: '\$ ',
                        prefixIcon: Icon(Icons.attach_money),
                        hintText: '0.00',
                      ),
                      inputFormatters: [
                        FilteringTextInputFormatter.allow(RegExp(r'^\d*\.?\d{0,2}')),
                      ],
                      validator: (value) {
                        if (value == null || value.isEmpty) return 'Amount is required';
                        final amount = double.tryParse(value);
                        if (amount == null || amount <= 0) return 'Enter a valid amount';
                        if (_selectedInvoice != null && amount > _selectedInvoice!.balanceDue) {
                          return 'Amount exceeds balance due';
                        }
                        return null;
                      },
                    ),
                    const SizedBox(height: 20),
                    // Payment method
                    Text('Payment Method', style: AppTextStyles.labelLarge),
                    const SizedBox(height: 8),
                    DropdownButtonFormField<PaymentMethod>(
                      value: _selectedMethod,
                      decoration: const InputDecoration(
                        prefixIcon: Icon(Icons.payment),
                      ),
                      items: PaymentMethod.values.map((method) {
                        return DropdownMenuItem(
                          value: method,
                          child: Text(method.displayName),
                        );
                      }).toList(),
                      onChanged: (method) {
                        if (method != null) {
                          setState(() => _selectedMethod = method);
                        }
                      },
                    ),
                    const SizedBox(height: 20),
                    // Payment date
                    Text('Payment Date', style: AppTextStyles.labelLarge),
                    const SizedBox(height: 8),
                    InkWell(
                      onTap: _pickDate,
                      child: InputDecorator(
                        decoration: const InputDecoration(
                          prefixIcon: Icon(Icons.calendar_today_outlined),
                        ),
                        child: Text(dateFormat.format(_paymentDate)),
                      ),
                    ),
                    const SizedBox(height: 20),
                    // Reference number
                    Text('Reference Number', style: AppTextStyles.labelLarge),
                    const SizedBox(height: 8),
                    TextFormField(
                      controller: _referenceController,
                      decoration: const InputDecoration(
                        hintText: 'Transaction or check number (optional)',
                        prefixIcon: Icon(Icons.tag),
                      ),
                    ),
                    const SizedBox(height: 20),
                    // Notes
                    Text('Notes', style: AppTextStyles.labelLarge),
                    const SizedBox(height: 8),
                    TextFormField(
                      controller: _notesController,
                      maxLines: 3,
                      decoration: const InputDecoration(
                        hintText: 'Payment notes (optional)',
                      ),
                    ),
                    const SizedBox(height: 32),
                    SizedBox(
                      width: double.infinity,
                      height: 52,
                      child: ElevatedButton(
                        onPressed: _isSaving ? null : _save,
                        child: _isSaving
                            ? const SizedBox(
                                width: 24,
                                height: 24,
                                child: CircularProgressIndicator(strokeWidth: 2.5, color: Colors.white),
                              )
                            : const Text('Record Payment'),
                      ),
                    ),
                    const SizedBox(height: 32),
                  ],
                ),
              ),
            ),
    );
  }
}
