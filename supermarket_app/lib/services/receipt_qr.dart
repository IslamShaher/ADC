import 'dart:convert';

/// What the customer scanned when adding a receipt to their history.
sealed class ReceiptQrPayload {
  const ReceiptQrPayload();

  static ReceiptQrPayload parse(String raw) {
    final text = raw.trim();
    final store = StoreReceiptQr.tryParse(text);
    if (store != null) return store;
    final eta = EgyptEReceiptQr.tryParse(text);
    if (eta != null) return eta;
    final zatca = ZatcaReceiptQr.tryParse(text);
    if (zatca != null) return zatca;
    return UnknownQr(text);
  }
}

/// Our own code, printed on the receipt (or shown on the customer display)
/// by the POS integration: `HMR1|<store>|<receiptNo>|<yyyyMMddHHmm>|<totalPiasters>|<sig>`
///
/// The POS has already uploaded the itemised basket under this receipt
/// number, so scanning it lets the customer claim the basket in one tap.
/// The signature stops people inventing receipt numbers.
class StoreReceiptQr extends ReceiptQrPayload {
  const StoreReceiptQr({
    required this.storeCode,
    required this.receiptNo,
    required this.issuedAt,
    required this.totalPiasters,
    required this.signature,
  });

  final String storeCode;
  final String receiptNo;
  final DateTime issuedAt;
  final int totalPiasters;
  final String signature;

  String get claimKey => '$storeCode/$receiptNo';

  static StoreReceiptQr? tryParse(String text) {
    final parts = text.split('|');
    if (parts.length != 6 || parts[0] != 'HMR1') return null;
    final ts = parts[3];
    if (ts.length != 12 || int.tryParse(ts) == null) return null;
    final total = int.tryParse(parts[4]);
    if (total == null) return null;
    return StoreReceiptQr(
      storeCode: parts[1],
      receiptNo: parts[2],
      issuedAt: DateTime(
        int.parse(ts.substring(0, 4)),
        int.parse(ts.substring(4, 6)),
        int.parse(ts.substring(6, 8)),
        int.parse(ts.substring(8, 10)),
        int.parse(ts.substring(10, 12)),
      ),
      totalPiasters: total,
      signature: parts[5],
    );
  }
}

/// QR printed on receipts issued under Egypt's Tax Authority (ETA) B2C
/// e-receipt system. It links to the receipt on the ETA portal by its UUID.
///
/// Unverified: whether the public portal shows item lines to an anonymous
/// scanner. Until tested with real receipts, the app sends the UUID to the
/// backend, which matches it against the retailer's own POS records.
class EgyptEReceiptQr extends ReceiptQrPayload {
  const EgyptEReceiptQr({required this.url, this.uuid});

  final String url;
  final String? uuid;

  static EgyptEReceiptQr? tryParse(String text) {
    final uri = Uri.tryParse(text);
    if (uri == null || !uri.hasScheme || !uri.host.endsWith('eta.gov.eg')) return null;
    final m = RegExp(r'[0-9A-Fa-f]{64}').firstMatch(text);
    return EgyptEReceiptQr(url: text, uuid: m?.group(0)?.toLowerCase());
  }
}

/// QR on Saudi (ZATCA) simplified tax invoices: Base64 of TLV records.
/// Tags 1–5 hold seller name, VAT number, timestamp, total with VAT and the
/// VAT amount. Phase 2 adds cryptographic tags. There are no item lines, so
/// this can only prove a receipt is genuine and match it to POS data.
class ZatcaReceiptQr extends ReceiptQrPayload {
  const ZatcaReceiptQr({
    required this.sellerName,
    required this.vatNumber,
    required this.timestamp,
    required this.total,
    required this.vat,
  });

  final String sellerName;
  final String vatNumber;
  final DateTime? timestamp;
  final String total;
  final String vat;

  static ZatcaReceiptQr? tryParse(String text) {
    if (text.length < 20 || !RegExp(r'^[A-Za-z0-9+/=]+$').hasMatch(text)) return null;
    final List<int> bytes;
    try {
      bytes = base64.decode(text);
    } on FormatException {
      return null;
    }
    final fields = <int, String>{};
    var i = 0;
    while (i + 2 <= bytes.length) {
      final tag = bytes[i];
      final len = bytes[i + 1];
      if (i + 2 + len > bytes.length) return null;
      if (tag >= 1 && tag <= 5) {
        try {
          fields[tag] = utf8.decode(bytes.sublist(i + 2, i + 2 + len));
        } on FormatException {
          return null;
        }
      }
      i += 2 + len;
    }
    if (i != bytes.length || !fields.containsKey(1) || !fields.containsKey(4)) return null;
    return ZatcaReceiptQr(
      sellerName: fields[1]!,
      vatNumber: fields[2] ?? '',
      timestamp: DateTime.tryParse(fields[3] ?? ''),
      total: fields[4]!,
      vat: fields[5] ?? '',
    );
  }

  /// Builds a phase 1 QR payload; used in tests and demos.
  static String encode({
    required String sellerName,
    required String vatNumber,
    required String timestampIso,
    required String total,
    required String vat,
  }) {
    final out = <int>[];
    void add(int tag, String value) {
      final b = utf8.encode(value);
      out
        ..add(tag)
        ..add(b.length)
        ..addAll(b);
    }

    add(1, sellerName);
    add(2, vatNumber);
    add(3, timestampIso);
    add(4, total);
    add(5, vat);
    return base64.encode(out);
  }
}

class UnknownQr extends ReceiptQrPayload {
  const UnknownQr(this.text);
  final String text;
}
