import 'dart:convert';
import 'dart:math' as math;

import 'package:crypto/crypto.dart';

import '../core/money.dart';
import '../models/counter.dart';
import '../models/customer.dart';
import '../models/product.dart';
import '../models/purchase.dart';
import '../services/catalog_matcher.dart';
import '../services/member_token.dart';
import '../services/receipt_qr.dart';
import 'seed.dart' as seed;

class BackendException implements Exception {
  const BackendException(this.messageEn, this.messageAr);
  final String messageEn;
  final String messageAr;
  String message(bool arabic) => arabic ? messageAr : messageEn;
  @override
  String toString() => messageEn;
}

/// Everything the app needs from the server. The HTTP contract is in
/// docs/API.md; [MockBackend] keeps it all in memory for the prototype.
abstract class BackendApi {
  Future<void> requestOtp(String phone);
  Future<Customer> verifyOtp(String phone, String code, {String name});

  Future<List<Category>> categories();
  Future<List<Product>> products();
  Future<List<CounterItem>> counterItems();

  /// Every purchase saved under the customer's phone number.
  Future<List<Purchase>> purchases(String customerId);

  /// Claim a basket the POS already uploaded, using the QR on the receipt.
  Future<Purchase> claimStoreReceipt(String customerId, StoreReceiptQr qr);

  /// Claim using a tax-authority QR (Egypt ETA, KSA ZATCA): the server
  /// matches it to the retailer's own POS records by time and total.
  Future<Purchase> claimTaxReceipt(String customerId, ReceiptQrPayload qr);

  /// Save lines the customer confirmed after photographing a receipt.
  Future<Purchase> submitReceiptPhoto(String customerId, List<ProductMatch> confirmed,
      {DateTime? date});

  /// Saves an app order or a collected counter order to the history.
  Future<Purchase> recordAppPurchase(String customerId, Purchase purchase);

  // ---- Called by the POS integration, not by the app. Included in the
  // mock so the demo can play the cashier's part. ----

  /// The cashier scanned the member QR (or typed the phone number); the POS
  /// sends the itemised basket.
  Future<Purchase> posCheckout({
    required String memberTokenOrPhone,
    required List<PurchaseLine> lines,
    required String storeName,
  });
}

class MockBackend implements BackendApi {
  MockBackend({DateTime Function()? clock, this.latency = const Duration(milliseconds: 350)})
      : _clock = clock ?? DateTime.now {
    final now = _clock();
    _purchasesByPhone[seed.demoPhone] = seed.demoHistory(now);
    _seedPendingReceipt(now);
  }

  final DateTime Function() _clock;
  final Duration latency;

  static const _receiptKey = 'demo-pos-signing-key';

  final _customersByPhone = <String, Customer>{};
  final _customersById = <String, Customer>{};
  final _purchasesByPhone = <String, List<Purchase>>{};

  /// Baskets uploaded by the POS but not linked to anyone yet, by claim key.
  final _pending = <String, Purchase>{};
  var _seq = 1;

  /// A QR the demo can "scan" to claim the pending basket.
  late final String demoReceiptQr;

  Map<String, Product> get _catalog => {for (final p in seed.products) p.id: p};

  Future<void> _wait() => Future<void>.delayed(latency);

  @override
  Future<void> requestOtp(String phone) async {
    await _wait();
    if (!RegExp(r'^01[0125]\d{8}$').hasMatch(phone)) {
      throw const BackendException(
        'Enter an 11-digit Egyptian mobile number starting with 01.',
        'اكتب رقم موبايل مصري من ١١ رقم يبدأ بـ 01.',
      );
    }
  }

  @override
  Future<Customer> verifyOtp(String phone, String code, {String name = ''}) async {
    await _wait();
    if (code != '1234') {
      throw const BackendException('Wrong code. In this demo the code is 1234.',
          'الكود غلط. في النسخة التجريبية الكود 1234.');
    }
    return _customersByPhone.putIfAbsent(phone, () {
      final c = Customer(
        id: 'C${1000 + _customersByPhone.length}',
        phone: phone,
        name: name.isEmpty ? (phone == seed.demoPhone ? 'Mona' : '') : name,
        deviceSecret: sha256.convert(utf8.encode('$phone-${_clock().microsecondsSinceEpoch}')).toString(),
      );
      _customersById[c.id] = c;
      return c;
    });
  }

  @override
  Future<List<Category>> categories() async => seed.categories;

  @override
  Future<List<Product>> products() async => seed.products;

  @override
  Future<List<CounterItem>> counterItems() async => seed.counterItems;

  Customer _customer(String id) {
    final c = _customersById[id];
    if (c == null) throw const BackendException('Please sign in again.', 'سجّل الدخول مرة تانية.');
    return c;
  }

  List<Purchase> _historyOf(Customer c) => _purchasesByPhone.putIfAbsent(c.phone, () => []);

  void _save(Customer c, Purchase p) {
    final list = _historyOf(c)..add(p);
    list.sort((a, b) => b.date.compareTo(a.date));
  }

  @override
  Future<List<Purchase>> purchases(String customerId) async {
    await _wait();
    return List.unmodifiable(_historyOf(_customer(customerId)));
  }

  @override
  Future<Purchase> claimStoreReceipt(String customerId, StoreReceiptQr qr) async {
    await _wait();
    final c = _customer(customerId);
    if (_signReceipt(qr) != qr.signature) {
      throw const BackendException('This receipt code is not valid.', 'كود الفاتورة غير صالح.');
    }
    if (_historyOf(c).any((p) => p.id == qr.claimKey)) {
      throw const BackendException('This receipt is already in your history.', 'الفاتورة دي محفوظة عندك بالفعل.');
    }
    final basket = _pending.remove(qr.claimKey);
    if (basket == null) {
      throw const BackendException('This receipt was already claimed by another account.',
          'الفاتورة دي اتسجلت على حساب تاني.');
    }
    final claimed = Purchase(
      id: qr.claimKey,
      storeName: basket.storeName,
      date: basket.date,
      source: PurchaseSource.receiptQr,
      lines: basket.lines,
      total: basket.total,
    );
    _save(c, claimed);
    return claimed;
  }

  @override
  Future<Purchase> claimTaxReceipt(String customerId, ReceiptQrPayload qr) async {
    await _wait();
    // A real server looks up the POS transaction with the same receipt UUID
    // (ETA) or the same store, timestamp and total (ZATCA). The mock only
    // knows its one pending basket.
    if (_pending.isEmpty) {
      throw const BackendException(
        'We could not find this receipt in our stores yet. Try again in a few minutes.',
        'لسه مش لاقيين الفاتورة دي في فروعنا. جرّب بعد شوية.',
      );
    }
    final key = _pending.keys.first;
    final parts = key.split('/');
    final basket = _pending[key]!;
    return claimStoreReceipt(
      customerId,
      StoreReceiptQr(
        storeCode: parts[0],
        receiptNo: parts[1],
        issuedAt: basket.date,
        totalPiasters: basket.total.piasters,
        signature: _signRaw(parts[0], parts[1], basket.date, basket.total.piasters),
      ),
    );
  }

  @override
  Future<Purchase> submitReceiptPhoto(String customerId, List<ProductMatch> confirmed,
      {DateTime? date}) async {
    await _wait();
    final c = _customer(customerId);
    final lines = [
      for (final m in confirmed)
        if (m.product != null)
          PurchaseLine(
            productId: m.product!.id,
            quantity: m.line.quantity,
            lineTotal: Money.fromPounds(m.line.lineTotal),
            rawText: m.line.raw,
          ),
    ];
    if (lines.isEmpty) {
      throw const BackendException('No items were recognised on this receipt.', 'مفيش أصناف اتعرفت في الفاتورة دي.');
    }
    final p = Purchase(
      id: 'R${_seq++}',
      storeName: 'Receipt photo',
      date: date ?? _clock(),
      source: PurchaseSource.receiptPhoto,
      lines: lines,
      total: lines.fold(Money.zero, (s, l) => s + l.lineTotal),
    );
    _save(c, p);
    return p;
  }

  @override
  Future<Purchase> recordAppPurchase(String customerId, Purchase purchase) async {
    _save(_customer(customerId), purchase);
    return purchase;
  }

  @override
  Future<Purchase> posCheckout({
    required String memberTokenOrPhone,
    required List<PurchaseLine> lines,
    required String storeName,
  }) async {
    await _wait();
    Customer? c;
    if (memberTokenOrPhone.startsWith('HM1.')) {
      final id = MemberToken.verify(memberTokenOrPhone, _clock(), (id) => _customersById[id]?.deviceSecret ?? '');
      c = id == null ? null : _customersById[id];
      if (c == null) {
        throw const BackendException('The member code expired. Ask the customer to refresh it.',
            'كود العضوية انتهى. اطلب من العميل يحدّثه.');
      }
    }
    final p = Purchase(
      id: 'P${_seq++}',
      storeName: storeName,
      date: _clock(),
      source: PurchaseSource.posLinked,
      lines: lines,
      total: lines.fold(Money.zero, (s, l) => s + l.lineTotal),
    );
    if (c != null) {
      _save(c, p);
    } else {
      // Phone typed by the cashier: saved even if the customer has no app yet.
      final list = _purchasesByPhone.putIfAbsent(memberTokenOrPhone, () => [])..add(p);
      list.sort((a, b) => b.date.compareTo(a.date));
    }
    return p;
  }

  /// A random realistic basket for the "cashier scans my code" demo.
  List<PurchaseLine> randomBasket() {
    final rnd = math.Random();
    final picks = [...seed.products]..shuffle(rnd);
    return [
      for (final p in picks.take(5 + rnd.nextInt(4)))
        () {
          final qty = p.soldBy == SoldBy.weight ? (2 + rnd.nextInt(6)) * 0.25 : 1.0 + rnd.nextInt(3);
          return PurchaseLine(productId: p.id, quantity: qty, lineTotal: p.price * qty);
        }(),
    ];
  }

  void _seedPendingReceipt(DateTime now) {
    final cat = _catalog;
    final date = now.subtract(const Duration(hours: 2));
    final lines = [
      PurchaseLine(productId: 'milk', quantity: 2, lineTotal: cat['milk']!.price * 2),
      PurchaseLine(productId: 'cheese', quantity: 1, lineTotal: cat['cheese']!.price),
      PurchaseLine(productId: 'toast', quantity: 2, lineTotal: cat['toast']!.price * 2),
      PurchaseLine(productId: 'bananas', quantity: 1.25, lineTotal: cat['bananas']!.price * 1.25),
      PurchaseLine(productId: 'croissant', quantity: 4, lineTotal: cat['croissant']!.price * 4),
    ];
    final total = lines.fold(Money.zero, (s, l) => s + l.lineTotal);
    _pending['NC01/48213'] = Purchase(
      id: 'NC01/48213',
      storeName: 'Hyper New Cairo',
      date: date,
      source: PurchaseSource.receiptQr,
      lines: lines,
      total: total,
    );
    demoReceiptQr =
        'HMR1|NC01|48213|${_stamp(date)}|${total.piasters}|${_signRaw('NC01', '48213', date, total.piasters)}';
  }

  static String _stamp(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}${_two(d.month)}${_two(d.day)}${_two(d.hour)}${_two(d.minute)}';
  static String _two(int v) => v.toString().padLeft(2, '0');

  String _signReceipt(StoreReceiptQr qr) =>
      _signRaw(qr.storeCode, qr.receiptNo, qr.issuedAt, qr.totalPiasters);

  String _signRaw(String store, String no, DateTime at, int total) => Hmac(sha256, utf8.encode(_receiptKey))
      .convert(utf8.encode('$store|$no|${_stamp(at)}|$total'))
      .toString()
      .substring(0, 10);
}
