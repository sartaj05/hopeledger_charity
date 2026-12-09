class RazorpayOrder {
  const RazorpayOrder({
    required this.donationId,
    required this.transactionId,
    required this.keyId,
    required this.orderId,
    required this.amountInMinorUnits,
    required this.currency,
    required this.receipt,
  });

  factory RazorpayOrder.fromJson(Map<String, dynamic> json) {
    final order = _asMap(json['order']);
    final donation = _asMap(json['donation']);
    return RazorpayOrder(
      donationId: _asInt(donation['id']),
      transactionId: _asString(donation['transaction_id']),
      keyId: _asString(json['key_id']),
      orderId: _asString(order['id']),
      amountInMinorUnits: _asInt(order['amount']),
      currency: _asString(order['currency'], fallback: 'INR'),
      receipt: _asString(order['receipt']),
    );
  }

  final int donationId;
  final String transactionId;
  final String keyId;
  final String orderId;
  final int amountInMinorUnits;
  final String currency;
  final String receipt;

  bool get isValid =>
      donationId > 0 &&
      keyId.isNotEmpty &&
      orderId.isNotEmpty &&
      amountInMinorUnits > 0;
}

class DonationPaymentReceipt {
  const DonationPaymentReceipt({
    required this.donationId,
    required this.transactionId,
    required this.status,
    required this.amount,
    this.taxReceiptNumber,
    this.taxReceiptDeliveryStatus,
  });

  factory DonationPaymentReceipt.fromJson(Map<String, dynamic> json) {
    final donation = _asMap(json['donation']);
    return DonationPaymentReceipt(
      donationId: _asInt(donation['id']),
      transactionId: _asString(donation['transaction_id']),
      status: _asString(donation['status']),
      amount: _asDouble(donation['amount']),
      taxReceiptNumber: _nullableString(donation['tax_receipt_number']),
      taxReceiptDeliveryStatus: _nullableString(
        donation['tax_receipt_delivery_status'],
      ),
    );
  }

  final int donationId;
  final String transactionId;
  final String status;
  final double amount;
  final String? taxReceiptNumber;
  final String? taxReceiptDeliveryStatus;

  bool get isSuccessful => status == 'SUCCESS';
}

int _asInt(Object? value) => int.tryParse('$value') ?? 0;

double _asDouble(Object? value) => double.tryParse('$value') ?? 0;

String _asString(Object? value, {String fallback = ''}) {
  final text = value?.toString().trim();
  return text == null || text.isEmpty || text == 'null' ? fallback : text;
}

String? _nullableString(Object? value) {
  final text = _asString(value);
  return text.isEmpty || text == 'null' ? null : text;
}

Map<String, dynamic> _asMap(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) {
    return value.map((key, item) => MapEntry('$key', item));
  }
  return <String, dynamic>{};
}
