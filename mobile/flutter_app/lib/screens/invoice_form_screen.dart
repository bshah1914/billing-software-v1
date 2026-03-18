import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';
import '../models/client.dart';
import '../models/invoice.dart';
import '../services/client_service.dart';
import '../services/invoice_service.dart';
import '../utils/api_client.dart';
import '../utils/constants.dart';

class InvoiceFormScreen extends StatefulWidget {
  final Invoice? invoice;

  const InvoiceFormScreen({super.key, this.invoice});

  @override
  State<InvoiceFormScreen> createState() => _InvoiceFormScreenState();
}

class _InvoiceFormScreenState extends State<InvoiceFormScreen> {
  final _formKey = GlobalKey<FormState>();
  final InvoiceService _invoiceService = InvoiceService();
  final ClientService _clientService = ClientService();

  List<Client> _clients = [];
  Client? _selectedClient;
  DateTime _issueDate = DateTime.now();
  DateTime _dueDate = DateTime.now().add(const Duration(days: 30));
  final _notesController = TextEditingController();
  final _termsController = TextEditingController();
  final _discountController = TextEditingController(text: '0');

  List<_InvoiceItemData> _items = [];
  bool _isLoading = false;
  bool _isSaving = false;
  bool get _isEditing => widget.invoice != null;

  @override
  void initState() {
    super.initState();
    _loadClients();
    if (_isEditing) {
      _populateForm();
    } else {
      _items.add(_InvoiceItemData());
    }
  }

  @override
  void dispose() {
    _notesController.dispose();
    _termsController.dispose();
    _discountController.dispose();
    for (final item in _items) {
      item.dispose();
    }
    super.dispose();
  }

  void _populateForm() {
    final invoice = widget.invoice!;
    _issueDate = invoice.issueDate;
    _dueDate = invoice.dueDate;
    _notesController.text = invoice.notes ?? '';
    _termsController.text = invoice.terms ?? '';
    _discountController.text = invoice.discountAmount.toStringAsFixed(2);
    _items = invoice.items.map((item) {
      return _InvoiceItemData(
        description: item.description,
        quantity: item.quantity,
        unitPrice: item.unitPrice,
        taxRate: item.taxRate,
      );
    }).toList();
    if (_items.isEmpty) {
      _items.add(_InvoiceItemData());
    }
  }

  Future<void> _loadClients() async {
    setState(() => _isLoading = true);
    try {
      final clients = await _clientService.getClients(limit: 100);
      if (!mounted) return;
      setState(() {
        _clients = clients;
        if (_isEditing && widget.invoice != null) {
          _selectedClient = _clients
              .where((c) => c.id == widget.invoice!.clientId)
              .firstOrNull;
        }
        _isLoading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _isLoading = false);
    }
  }

  double get _subtotal => _items.fold(0.0, (sum, item) => sum + item.amount);
  double get _taxTotal => _items.fold(0.0, (sum, item) => sum + item.taxAmount);
  double get _discount => double.tryParse(_discountController.text) ?? 0;
  double get _totalAmount => _subtotal + _taxTotal - _discount;

  Future<void> _pickDate(BuildContext context, bool isIssueDate) async {
    final picked = await showDatePicker(
      context: context,
      initialDate: isIssueDate ? _issueDate : _dueDate,
      firstDate: DateTime(2020),
      lastDate: DateTime(2030),
    );
    if (picked != null) {
      setState(() {
        if (isIssueDate) {
          _issueDate = picked;
          if (_dueDate.isBefore(_issueDate)) {
            _dueDate = _issueDate.add(const Duration(days: 30));
          }
        } else {
          _dueDate = picked;
        }
      });
    }
  }

  void _addItem() {
    setState(() => _items.add(_InvoiceItemData()));
  }

  void _removeItem(int index) {
    if (_items.length <= 1) return;
    setState(() {
      _items[index].dispose();
      _items.removeAt(index);
    });
  }

  Future<void> _save({bool send = false}) async {
    if (!_formKey.currentState!.validate()) return;
    if (_selectedClient == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Please select a client'),
          backgroundColor: AppColors.error,
        ),
      );
      return;
    }

    setState(() => _isSaving = true);

    try {
      final itemsData = _items.map((item) => {
        'description': item.descriptionController.text,
        'quantity': double.tryParse(item.quantityController.text) ?? 1,
        'unit_price': double.tryParse(item.priceController.text) ?? 0,
        'tax_rate': double.tryParse(item.taxController.text) ?? 0,
      }).toList();

      Invoice result;
      if (_isEditing) {
        result = await _invoiceService.updateInvoice(
          widget.invoice!.id,
          clientId: _selectedClient!.id,
          issueDate: _issueDate,
          dueDate: _dueDate,
          items: itemsData,
          notes: _notesController.text.isNotEmpty ? _notesController.text : null,
          terms: _termsController.text.isNotEmpty ? _termsController.text : null,
          discountAmount: _discount > 0 ? _discount : null,
        );
      } else {
        result = await _invoiceService.createInvoice(
          clientId: _selectedClient!.id,
          issueDate: _issueDate,
          dueDate: _dueDate,
          items: itemsData,
          notes: _notesController.text.isNotEmpty ? _notesController.text : null,
          terms: _termsController.text.isNotEmpty ? _termsController.text : null,
          discountAmount: _discount > 0 ? _discount : null,
        );
      }

      if (send) {
        await _invoiceService.sendInvoice(result.id);
      }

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
          content: Text('Failed to save invoice'),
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
        title: Text(
          _isEditing ? 'Edit Invoice' : 'New Invoice',
          style: AppTextStyles.headlineSmall,
        ),
        actions: [
          if (!_isSaving)
            TextButton(
              onPressed: () => _save(send: false),
              child: const Text('Save'),
            ),
        ],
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
                    // Client dropdown
                    Text('Client', style: AppTextStyles.labelLarge),
                    const SizedBox(height: 8),
                    DropdownButtonFormField<Client>(
                      value: _selectedClient,
                      decoration: const InputDecoration(
                        hintText: 'Select a client',
                        prefixIcon: Icon(Icons.person_outlined),
                      ),
                      items: _clients.map((client) {
                        return DropdownMenuItem(
                          value: client,
                          child: Text(client.name),
                        );
                      }).toList(),
                      onChanged: (client) {
                        setState(() => _selectedClient = client);
                      },
                      validator: (value) {
                        if (value == null) return 'Please select a client';
                        return null;
                      },
                    ),
                    const SizedBox(height: 20),
                    // Date pickers
                    Row(
                      children: [
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text('Issue Date', style: AppTextStyles.labelLarge),
                              const SizedBox(height: 8),
                              InkWell(
                                onTap: () => _pickDate(context, true),
                                child: InputDecorator(
                                  decoration: const InputDecoration(
                                    prefixIcon: Icon(Icons.calendar_today_outlined),
                                  ),
                                  child: Text(dateFormat.format(_issueDate)),
                                ),
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text('Due Date', style: AppTextStyles.labelLarge),
                              const SizedBox(height: 8),
                              InkWell(
                                onTap: () => _pickDate(context, false),
                                child: InputDecorator(
                                  decoration: const InputDecoration(
                                    prefixIcon: Icon(Icons.event_outlined),
                                  ),
                                  child: Text(dateFormat.format(_dueDate)),
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 24),
                    // Line Items
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text('Line Items', style: AppTextStyles.titleLarge),
                        TextButton.icon(
                          onPressed: _addItem,
                          icon: const Icon(Icons.add, size: 18),
                          label: const Text('Add Item'),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    ..._items.asMap().entries.map((entry) {
                      final index = entry.key;
                      final item = entry.value;
                      return _buildItemCard(index, item);
                    }),
                    const SizedBox(height: 20),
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
                          _buildTotalRow('Subtotal', currencyFormat.format(_subtotal)),
                          const SizedBox(height: 8),
                          _buildTotalRow('Tax', currencyFormat.format(_taxTotal)),
                          const SizedBox(height: 8),
                          Row(
                            children: [
                              Text('Discount', style: AppTextStyles.bodyMedium),
                              const Spacer(),
                              SizedBox(
                                width: 100,
                                child: TextFormField(
                                  controller: _discountController,
                                  keyboardType: const TextInputType.numberWithOptions(decimal: true),
                                  textAlign: TextAlign.right,
                                  decoration: const InputDecoration(
                                    prefixText: '\$ ',
                                    isDense: true,
                                    contentPadding: EdgeInsets.symmetric(horizontal: 8, vertical: 8),
                                  ),
                                  inputFormatters: [
                                    FilteringTextInputFormatter.allow(RegExp(r'^\d*\.?\d{0,2}')),
                                  ],
                                  onChanged: (_) => setState(() {}),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 8),
                          const Divider(),
                          const SizedBox(height: 8),
                          _buildTotalRow(
                            'Total',
                            currencyFormat.format(_totalAmount),
                            isBold: true,
                          ),
                        ],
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
                        hintText: 'Notes for the client (optional)',
                      ),
                    ),
                    const SizedBox(height: 16),
                    // Terms
                    Text('Terms & Conditions', style: AppTextStyles.labelLarge),
                    const SizedBox(height: 8),
                    TextFormField(
                      controller: _termsController,
                      maxLines: 3,
                      decoration: const InputDecoration(
                        hintText: 'Payment terms (optional)',
                      ),
                    ),
                    const SizedBox(height: 32),
                    // Action buttons
                    Row(
                      children: [
                        Expanded(
                          child: OutlinedButton(
                            onPressed: _isSaving ? null : () => _save(send: false),
                            child: _isSaving
                                ? const SizedBox(
                                    width: 20,
                                    height: 20,
                                    child: CircularProgressIndicator(strokeWidth: 2),
                                  )
                                : const Text('Save Draft'),
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: ElevatedButton(
                            onPressed: _isSaving ? null : () => _save(send: true),
                            child: _isSaving
                                ? const SizedBox(
                                    width: 20,
                                    height: 20,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                      color: Colors.white,
                                    ),
                                  )
                                : const Text('Save & Send'),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 32),
                  ],
                ),
              ),
            ),
    );
  }

  Widget _buildItemCard(int index, _InvoiceItemData item) {
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppColors.divider),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text('Item ${index + 1}', style: AppTextStyles.labelLarge),
              if (_items.length > 1)
                IconButton(
                  icon: const Icon(Icons.delete_outline, color: AppColors.error, size: 20),
                  onPressed: () => _removeItem(index),
                  constraints: const BoxConstraints(),
                  padding: EdgeInsets.zero,
                ),
            ],
          ),
          const SizedBox(height: 10),
          TextFormField(
            controller: item.descriptionController,
            decoration: const InputDecoration(
              labelText: 'Description',
              hintText: 'Item description',
            ),
            validator: (value) {
              if (value == null || value.trim().isEmpty) {
                return 'Description is required';
              }
              return null;
            },
          ),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                flex: 2,
                child: TextFormField(
                  controller: item.quantityController,
                  keyboardType: const TextInputType.numberWithOptions(decimal: true),
                  decoration: const InputDecoration(labelText: 'Qty'),
                  inputFormatters: [
                    FilteringTextInputFormatter.allow(RegExp(r'^\d*\.?\d{0,2}')),
                  ],
                  onChanged: (_) => setState(() {}),
                  validator: (value) {
                    if (value == null || value.isEmpty) return 'Required';
                    if (double.tryParse(value) == null || double.parse(value) <= 0) {
                      return 'Invalid';
                    }
                    return null;
                  },
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                flex: 3,
                child: TextFormField(
                  controller: item.priceController,
                  keyboardType: const TextInputType.numberWithOptions(decimal: true),
                  decoration: const InputDecoration(
                    labelText: 'Unit Price',
                    prefixText: '\$ ',
                  ),
                  inputFormatters: [
                    FilteringTextInputFormatter.allow(RegExp(r'^\d*\.?\d{0,2}')),
                  ],
                  onChanged: (_) => setState(() {}),
                  validator: (value) {
                    if (value == null || value.isEmpty) return 'Required';
                    if (double.tryParse(value) == null) return 'Invalid';
                    return null;
                  },
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                flex: 2,
                child: TextFormField(
                  controller: item.taxController,
                  keyboardType: const TextInputType.numberWithOptions(decimal: true),
                  decoration: const InputDecoration(
                    labelText: 'Tax %',
                    suffixText: '%',
                  ),
                  inputFormatters: [
                    FilteringTextInputFormatter.allow(RegExp(r'^\d*\.?\d{0,2}')),
                  ],
                  onChanged: (_) => setState(() {}),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Align(
            alignment: Alignment.centerRight,
            child: Text(
              'Amount: \$${item.totalAmount.toStringAsFixed(2)}',
              style: AppTextStyles.titleSmall.copyWith(
                color: AppColors.primary,
                fontWeight: FontWeight.w700,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildTotalRow(String label, String value, {bool isBold = false}) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(
          label,
          style: isBold ? AppTextStyles.titleMedium : AppTextStyles.bodyMedium,
        ),
        Text(
          value,
          style: isBold
              ? AppTextStyles.titleMedium.copyWith(
                  fontWeight: FontWeight.w700,
                  color: AppColors.primary,
                )
              : AppTextStyles.bodyMedium,
        ),
      ],
    );
  }
}

class _InvoiceItemData {
  final TextEditingController descriptionController;
  final TextEditingController quantityController;
  final TextEditingController priceController;
  final TextEditingController taxController;

  _InvoiceItemData({
    String description = '',
    double quantity = 1,
    double unitPrice = 0,
    double taxRate = 0,
  })  : descriptionController = TextEditingController(text: description),
        quantityController = TextEditingController(text: quantity.toString()),
        priceController = TextEditingController(text: unitPrice > 0 ? unitPrice.toString() : ''),
        taxController = TextEditingController(text: taxRate > 0 ? taxRate.toString() : '0');

  double get qty => double.tryParse(quantityController.text) ?? 0;
  double get price => double.tryParse(priceController.text) ?? 0;
  double get tax => double.tryParse(taxController.text) ?? 0;
  double get amount => qty * price;
  double get taxAmount => amount * tax / 100;
  double get totalAmount => amount + taxAmount;

  void dispose() {
    descriptionController.dispose();
    quantityController.dispose();
    priceController.dispose();
    taxController.dispose();
  }
}
