import '../core/money.dart';

/// Where a purchase record came from. Each path is explained in
/// docs/PRODUCT_DESIGN.md, section "Capturing in-store purchases".
enum PurchaseSource {
  /// The POS attached the customer (phone number or member QR) and pushed
  /// the itemised basket to the backend. Most accurate.
  posLinked,

  /// The customer scanned the QR printed on the receipt or shown on the
  /// customer display, and claimed a basket the POS had already uploaded.
  receiptQr,

  /// The customer photographed a paper receipt; OCR text was parsed and
  /// matched to the catalog. Works with no store integration, least accurate.
  receiptPhoto,

  /// An order placed in this app (pickup, curbside or delivery).
  appOrder,

  /// A deli or butcher counter order placed in this app.
  counterOrder,
}

class PurchaseLine {
  const PurchaseLine({
    required this.productId,
    required this.quantity,
    required this.lineTotal,
    this.rawText,
  });

  final String productId;

  /// Pieces, or kg for weighted items.
  final double quantity;
  final Money lineTotal;

  /// Original receipt text when the line came from OCR, for auditing.
  final String? rawText;
}

class Purchase {
  const Purchase({
    required this.id,
    required this.storeName,
    required this.date,
    required this.source,
    required this.lines,
    required this.total,
  });

  final String id;
  final String storeName;
  final DateTime date;
  final PurchaseSource source;
  final List<PurchaseLine> lines;
  final Money total;

  int get itemCount => lines.length;
}
