import 'package:flutter/foundation.dart';

import '../core/money.dart';
import '../models/order.dart';
import '../models/product.dart';

class CartModel extends ChangeNotifier {
  final List<CartLine> lines = [];

  int get count => lines.length;
  Money get subtotal => lines.fold(Money.zero, (s, l) => s + l.total);
  bool get isEmpty => lines.isEmpty;

  /// Step used by the + / − buttons: 1 piece, or 250 g for weighed items.
  static double stepFor(Product p) => p.soldBy == SoldBy.weight ? 0.25 : 1;

  double quantityOf(String productId) {
    for (final l in lines) {
      if (l.product.id == productId) return l.quantity;
    }
    return 0;
  }

  void add(Product p, [double? qty]) {
    final step = qty ?? stepFor(p);
    for (final l in lines) {
      if (l.product.id == p.id) {
        l.quantity += step;
        notifyListeners();
        return;
      }
    }
    lines.add(CartLine(product: p, quantity: step));
    notifyListeners();
  }

  void decrement(Product p) {
    for (final l in lines) {
      if (l.product.id == p.id) {
        l.quantity -= stepFor(p);
        if (l.quantity <= 0.0001) lines.remove(l);
        notifyListeners();
        return;
      }
    }
  }

  /// Adds every product with its usual quantity, skipping ones already in
  /// the cart. Returns how many were added.
  int addAll(Iterable<({Product product, double quantity})> items) {
    var added = 0;
    for (final i in items) {
      if (quantityOf(i.product.id) > 0) continue;
      lines.add(CartLine(product: i.product, quantity: i.quantity));
      added++;
    }
    if (added > 0) notifyListeners();
    return added;
  }

  void clear() {
    lines.clear();
    notifyListeners();
  }
}
