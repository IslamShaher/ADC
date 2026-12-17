import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/foundation.dart';

import '../core/money.dart';
import '../models/counter.dart';
import '../models/purchase.dart';
import '../services/notifications.dart';
import '../services/payment.dart';
import 'purchases.dart';

/// Deli and butcher counter orders.
///
/// In production the order lives on the server and the counter staff work
/// it on a tablet; the staff actions below ([accept], [startPreparing],
/// [markReady], [markCollected]) are what that tablet calls. The prototype
/// runs them in the app (Account > Counter staff screen) and can also play
/// the staff automatically for demos.
class CounterModel extends ChangeNotifier {
  CounterModel({
    required this.gateway,
    required this.notifications,
    required this.purchases,
    this.simulateStaff = true,
  });

  final PaymentGateway gateway;
  final NotificationCenter notifications;
  final PurchasesModel purchases;
  bool simulateStaff;

  /// Basket being built on the counter screen, per counter.
  final Map<CounterType, List<CounterOrderLine>> draft = {
    CounterType.butcher: [],
    CounterType.deli: [],
  };

  final List<CounterOrder> orders = [];
  final Map<String, PaymentResult> _payments = {};
  final List<Timer> _timers = [];
  final _rnd = math.Random();
  var _seq = 1;

  List<CounterOrder> get active => orders.where((o) => o.isActive).toList();

  void setSimulateStaff(bool value) {
    simulateStaff = value;
    notifyListeners();
  }

  Money draftEstimate(CounterType t) =>
      draft[t]!.fold(Money.zero, (s, l) => s + l.estimatedPrice);

  void addToDraft(CounterOrderLine line) {
    draft[line.item.counter]!.add(line);
    notifyListeners();
  }

  void removeFromDraft(CounterType t, CounterOrderLine line) {
    draft[t]!.remove(line);
    notifyListeners();
  }

  /// When the order should be ready, for display.
  DateTime readyEstimate(CounterType t, PickupMode mode, DateTime? at) {
    if (mode == PickupMode.scheduled && at != null) return at;
    final prep = draft[t]!.fold<int>(5, (m, l) => math.max(m, l.item.prepMinutes)) + 5;
    return DateTime.now().add(Duration(minutes: prep));
  }

  /// Pays (hold or charge depending on the method) and sends the order to
  /// the counter.
  Future<CounterOrder> placeOrder(
    CounterType type, {
    required PickupMode mode,
    required PayMethod method,
    DateTime? pickupAt,
  }) async {
    final lines = List<CounterOrderLine>.from(draft[type]!);
    if (lines.isEmpty) throw StateError('Empty counter order');
    final estimate = lines.fold(Money.zero, (s, l) => s + l.estimatedPrice);
    final id = 'CO${DateTime.now().millisecondsSinceEpoch}${_seq++}';
    final amount = settlementFor(method) == SettlementPlan.holdThenCapture
        ? authorizationFor(estimate)
        : estimate;
    final payment = await gateway.pay(amount, method, orderRef: id);
    final order = CounterOrder(
      id: id,
      counter: type,
      lines: lines,
      pickupMode: mode,
      pickupAt: pickupAt,
      createdAt: DateTime.now(),
      paymentAuthId: payment.reference,
      authorizedAmount: payment.amount,
    );
    _payments[id] = payment;
    orders.insert(0, order);
    draft[type]!.clear();
    notifyListeners();
    if (simulateStaff && mode != PickupMode.onArrival) _autoRun(order);
    return order;
  }

  /// "I'm here": the customer scanned the QR at the entrance or tapped the
  /// button. Orders waiting for arrival go to the counter now.
  void checkIn(CounterOrder order) {
    order.checkedIn = true;
    notifyListeners();
    notifications.push(AppNotification(
      titleEn: 'We started your order',
      titleAr: 'بدأنا تجهيز طلبك',
      bodyEn: 'The ${_counterEn(order.counter)} is preparing order ${order.pickupCode}. We will tell you when it is ready.',
      bodyAr: '${_counterAr(order.counter)} بيجهز طلب ${order.pickupCode}. هنبلغك أول ما يجهز.',
      orderId: order.id,
    ));
    if (simulateStaff) _autoRun(order);
  }

  // ---- Staff actions ----

  void accept(CounterOrder o) => _set(o, CounterOrderStatus.accepted);

  void startPreparing(CounterOrder o) => _set(o, CounterOrderStatus.preparing);

  /// Staff weighed the order; capture the real amount and tell the customer.
  Future<void> markReady(CounterOrder o, {Map<CounterOrderLine, double>? weights}) async {
    for (final l in o.lines) {
      l.actualKg = weights?[l] ?? l.actualKg ?? l.requestedKg;
    }
    final payment = _payments[o.id];
    if (payment != null) {
      await gateway.settle(payment, o.finalTotal);
      o.capturedAmount = payment.plan == SettlementPlan.payAtCounter ? Money.zero : o.finalTotal;
    }
    _set(o, CounterOrderStatus.ready);
    final payNoteEn = payment?.plan == SettlementPlan.payAtCounter
        ? 'Pay ${o.finalTotal.format()} at the counter.'
        : 'Final price after weighing: ${o.finalTotal.format()}.';
    final payNoteAr = payment?.plan == SettlementPlan.payAtCounter
        ? 'ادفع ${o.finalTotal.format(arabic: true)} عند الكاونتر.'
        : 'السعر النهائي بعد الوزن: ${o.finalTotal.format(arabic: true)}.';
    notifications.push(AppNotification(
      titleEn: 'Your ${_counterEn(o.counter)} order is ready',
      titleAr: 'طلب ${_counterAr(o.counter)} جاهز',
      bodyEn: 'Show code ${o.pickupCode} at the ${_counterEn(o.counter)} counter. $payNoteEn',
      bodyAr: 'وريهم الكود ${o.pickupCode} عند كاونتر ${_counterAr(o.counter)}. $payNoteAr',
      orderId: o.id,
    ));
  }

  Future<void> markCollected(CounterOrder o) async {
    _set(o, CounterOrderStatus.collected);
    // Counter purchases feed "Buy again" like any other purchase.
    final lines = [
      for (final l in o.lines)
        if (l.item.catalogProductId != null)
          PurchaseLine(productId: l.item.catalogProductId!, quantity: l.actualKg ?? l.requestedKg, lineTotal: l.finalPrice),
    ];
    if (lines.isNotEmpty) {
      await purchases.record(Purchase(
        id: o.id,
        storeName: 'Hyper New Cairo',
        date: DateTime.now(),
        source: PurchaseSource.counterOrder,
        lines: lines,
        total: lines.fold(Money.zero, (s, l) => s + l.lineTotal),
      ));
    }
  }

  Future<void> cancel(CounterOrder o) async {
    final payment = _payments[o.id];
    if (payment != null) await gateway.cancel(payment);
    _set(o, CounterOrderStatus.cancelled);
  }

  void _set(CounterOrder o, CounterOrderStatus s) {
    o.status = s;
    notifyListeners();
  }

  /// Demo: the counter accepts, prepares and weighs the order on its own.
  void _autoRun(CounterOrder o) {
    void later(int seconds, void Function() f) {
      _timers.add(Timer(Duration(seconds: seconds), () {
        if (o.isActive) f();
      }));
    }

    later(2, () => accept(o));
    later(5, () => startPreparing(o));
    later(11, () {
      // Staff rarely cut the exact weight: within about ±8%.
      final weights = {
        for (final l in o.lines) l: (l.requestedKg * (0.94 + _rnd.nextDouble() * 0.14) * 1000).round() / 1000,
      };
      markReady(o, weights: weights);
    });
  }

  static String _counterEn(CounterType t) => t == CounterType.butcher ? 'butcher' : 'deli';
  static String _counterAr(CounterType t) => t == CounterType.butcher ? 'الجزارة' : 'الديلي';

  @override
  void dispose() {
    for (final t in _timers) {
      t.cancel();
    }
    super.dispose();
  }
}
