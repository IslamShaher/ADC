import '../core/money.dart';
import '../services/payment.dart';
import 'product.dart';

enum Fulfilment { storePickup, curbside, delivery }

enum SubstitutionPreference { bestMatch, callMe, noSubstitutes }

class CartLine {
  CartLine({required this.product, required this.quantity});

  final Product product;

  /// Pieces, or kg for weighted products.
  double quantity;

  Money get total => product.price * quantity;
}

class TimeSlot {
  const TimeSlot(this.start, this.end);

  final DateTime start;
  final DateTime end;

  String label() {
    String hm(DateTime d) {
      final h = d.hour % 12 == 0 ? 12 : d.hour % 12;
      final ampm = d.hour < 12 ? 'am' : 'pm';
      return '$h$ampm';
    }

    return '${hm(start)}–${hm(end)}';
  }
}

class GroceryOrder {
  GroceryOrder({
    required this.id,
    required this.lines,
    required this.fulfilment,
    required this.slot,
    required this.payment,
    required this.substitution,
    required this.subtotal,
    required this.serviceFee,
    required this.createdAt,
  });

  final String id;
  final List<CartLine> lines;
  final Fulfilment fulfilment;
  final TimeSlot slot;
  final PayMethod payment;
  final SubstitutionPreference substitution;
  final Money subtotal;
  final Money serviceFee;
  final DateTime createdAt;

  Money get total => subtotal + serviceFee;
}
