import 'package:flutter/foundation.dart';

import '../data/backend.dart';
import '../models/purchase.dart';
import '../services/buy_again.dart';
import '../services/catalog_matcher.dart';
import '../services/notifications.dart';
import '../services/receipt_parser.dart';
import '../services/receipt_qr.dart';
import 'catalog.dart';
import 'session.dart';

/// The customer's purchase history (in store and in the app) and the
/// "Buy again" suggestions computed from it.
class PurchasesModel extends ChangeNotifier {
  PurchasesModel({
    required this.backend,
    required this.catalog,
    required this.session,
    required this.notifications,
    DateTime Function()? clock,
  }) : _clock = clock ?? DateTime.now {
    session.addListener(_onSession);
  }

  final BackendApi backend;
  final CatalogModel catalog;
  final SessionModel session;
  final NotificationCenter notifications;
  final DateTime Function() _clock;
  final _engine = const BuyAgainEngine();

  List<Purchase> purchases = [];
  List<BuyAgainSuggestion> suggestions = [];
  bool loading = false;
  String? _loadedFor;

  List<BuyAgainSuggestion> get usualBasket => _engine.usualBasket(suggestions);

  void _onSession() {
    final id = session.customer?.id;
    if (id == _loadedFor) return;
    _loadedFor = id;
    if (id == null) {
      purchases = [];
      suggestions = [];
      notifyListeners();
    } else {
      refresh();
    }
  }

  Future<void> refresh() async {
    final c = session.customer;
    if (c == null) return;
    loading = true;
    notifyListeners();
    purchases = await backend.purchases(c.id);
    _rank();
    loading = false;
    notifyListeners();
  }

  void _rank() {
    suggestions = _engine.rank(purchases: purchases, catalog: catalog.byId, now: _clock());
  }

  Future<Purchase> claimQr(ReceiptQrPayload qr) async {
    final c = session.customer!;
    final p = switch (qr) {
      StoreReceiptQr q => await backend.claimStoreReceipt(c.id, q),
      EgyptEReceiptQr() || ZatcaReceiptQr() => await backend.claimTaxReceipt(c.id, qr),
      UnknownQr() => throw const BackendException(
          'This QR is not a receipt we recognise.', 'الكود ده مش فاتورة معروفة لينا.'),
    };
    await refresh();
    return p;
  }

  /// Parses OCR text and matches each line to the catalog. Nothing is saved
  /// until the customer reviews the matches.
  List<ProductMatch> readReceiptText(String text) {
    final parsed = const ReceiptParser().parse(text);
    return CatalogMatcher(catalog.products).matchAll(parsed.lines);
  }

  Future<Purchase> saveReceiptPhoto(List<ProductMatch> confirmed) async {
    final p = await backend.submitReceiptPhoto(session.customer!.id, confirmed);
    await refresh();
    return p;
  }

  Future<void> record(Purchase p) async {
    final c = session.customer;
    if (c == null) return;
    await backend.recordAppPurchase(c.id, p);
    await refresh();
  }

  /// Demo only: plays the cashier scanning the member QR at the till.
  Future<Purchase?> simulateTillScan(String memberToken) async {
    final b = backend;
    if (b is! MockBackend) return null;
    final p = await b.posCheckout(
      memberTokenOrPhone: memberToken,
      lines: b.randomBasket(),
      storeName: 'Hyper New Cairo',
    );
    await refresh();
    notifications.push(AppNotification(
      titleEn: 'Receipt saved',
      titleAr: 'الفاتورة اتحفظت',
      bodyEn: '${p.itemCount} items from ${p.storeName} are now in My items.',
      bodyAr: '${p.itemCount} صنف من ${p.storeName} اتضافوا لمشترياتي.',
    ));
    return p;
  }
}
