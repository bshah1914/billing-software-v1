import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../models/invoice.dart';
import '../utils/constants.dart';

class InvoiceCard extends StatelessWidget {
  final Invoice invoice;
  final VoidCallback? onTap;

  const InvoiceCard({
    super.key,
    required this.invoice,
    this.onTap,
  });

  Color get _statusColor {
    switch (invoice.status) {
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

  @override
  Widget build(BuildContext context) {
    final currencyFormat = NumberFormat.currency(symbol: '\$', decimalDigits: 2);
    final dateFormat = DateFormat('MMM dd, yyyy');

    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            children: [
              Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          invoice.invoiceNumber,
                          style: AppTextStyles.titleMedium,
                        ),
                        const SizedBox(height: 4),
                        Text(
                          invoice.clientName ?? 'Unknown Client',
                          style: AppTextStyles.bodyMedium.copyWith(
                            color: AppColors.textSecondary,
                          ),
                        ),
                      ],
                    ),
                  ),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text(
                        currencyFormat.format(invoice.totalAmount),
                        style: AppTextStyles.titleMedium.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 10,
                          vertical: 4,
                        ),
                        decoration: BoxDecoration(
                          color: _statusColor.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: Text(
                          invoice.status.displayName,
                          style: AppTextStyles.labelSmall.copyWith(
                            color: _statusColor,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 12),
              const Divider(height: 1),
              const SizedBox(height: 12),
              Row(
                children: [
                  Icon(
                    Icons.calendar_today_outlined,
                    size: 14,
                    color: AppColors.textHint,
                  ),
                  const SizedBox(width: 4),
                  Text(
                    'Issued: ${dateFormat.format(invoice.issueDate)}',
                    style: AppTextStyles.caption,
                  ),
                  const Spacer(),
                  Icon(
                    Icons.event_outlined,
                    size: 14,
                    color: invoice.isPastDue ? AppColors.error : AppColors.textHint,
                  ),
                  const SizedBox(width: 4),
                  Text(
                    'Due: ${dateFormat.format(invoice.dueDate)}',
                    style: AppTextStyles.caption.copyWith(
                      color: invoice.isPastDue ? AppColors.error : null,
                    ),
                  ),
                ],
              ),
              if (invoice.balanceDue > 0 && invoice.balanceDue != invoice.totalAmount) ...[
                const SizedBox(height: 8),
                Row(
                  mainAxisAlignment: MainAxisAlignment.end,
                  children: [
                    Text(
                      'Balance: ${currencyFormat.format(invoice.balanceDue)}',
                      style: AppTextStyles.bodySmall.copyWith(
                        color: AppColors.warning,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
