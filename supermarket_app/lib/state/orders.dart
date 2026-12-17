import 'package:flutter/foundation.dart';

import '../core/money.dart';
import '../models/order.dart';
import '../models/purchase.dart';
import '../services/payment.dart';
import 'cart.dart';
import 'purchases.dart';

class OrdersModel extends ChangeNotifier {
  OrdersModel({required this.gateway, required this.cart, required this.purchases});

  final PaymentGateway gateway;
  final CartModel cart;
  final PurchasesModel purchases;
  final List<GroceryOrder> orders = [];
  var _seq = 1;

  static Money feeFor(Fulfilment f) => switch (f) {
        Fulfilment.storePickup => Money.zero,
        Fulfilment.curbside => Money.fromPounds(10),
        Fulfilment.delivery => Money.fromPounds(30),
      };

  /// Next pickup or delivery windows: two-hour slots from the next full hour.
  static List<TimeSlot> slots(DateTime now) {
    final out = <TimeSlot>[];
    var start = DateTime(now.year, now.month, now.day, now.hour + 2);
    while (out.length < 8) {
      if (start.hour >= 9 && start.hour <= 21) {
        out.add(TimeSlot(start, start.add(const Duration(hours: 2))));
      }
      start = start.add(const Duration(hours: 2));
    }
    return out;
  }

  Future<GroceryOrder> place({
    required Fulfilment fulfilment,
    required TimeSlot slot,
    required PayMethod payment,
    required SubstitutionPreference substitution,
  }) async {
    final lines = cart.lines.map((l) => CartLine(product: l.product, quantity: l.quantity)).toList();
    final order = GroceryOrder(
      id: 'G${1000 + _seq++}',
      lines: lines,
      fulfilment: fulfilment,
      slot: slot,
      payment: payment,
      substitution: substitution,
      subtotal: cart.subtotal,
      serviceFee: feeFor(fulfilment),
      createdAt: DateTime.now(),
    );
    // Weighed items and substitutions change the final total, so card
    // payments are held and captured when the order is packed.
    await gateway.pay(order.total, payment, orderRef: order.id);
    orders.insert(0, order);
    cart.clear();
    notifyListeners();
    await purchases.record(Purchase(
      id: order.id,
      storeName: 'App order',
      date: order.createdAt,
      source: PurchaseSource.appOrder,
      lines: [
        for (final l in lines) PurchaseLine(productId: l.product.id, quantity: l.quantity, lineTotal: l.total),
      ],
      total: order.subtotal,
    ));
    return order;
  }
}
