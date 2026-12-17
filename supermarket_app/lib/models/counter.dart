import '../core/money.dart';

enum CounterType { butcher, deli }

/// One choice the customer makes when ordering from a counter, such as
/// "Cut: cubes / strips / minced" or "Fat: 10% / 15% / 20%".
class CounterOption {
  const CounterOption({
    required this.id,
    required this.labelEn,
    required this.labelAr,
    required this.choicesEn,
    required this.choicesAr,
  });

  final String id;
  final String labelEn;
  final String labelAr;
  final List<String> choicesEn;
  final List<String> choicesAr;

  String label(bool arabic) => arabic ? labelAr : labelEn;
  String choice(int i, bool arabic) => arabic ? choicesAr[i] : choicesEn[i];
}

class CounterItem {
  const CounterItem({
    required this.id,
    required this.counter,
    required this.nameEn,
    required this.nameAr,
    required this.pricePerKg,
    required this.minKg,
    required this.stepKg,
    required this.prepMinutes,
    this.options = const [],
    this.colorValue = 0xFFFFCDD2,
    this.catalogProductId,
  });

  final String id;
  final CounterType counter;
  final String nameEn;
  final String nameAr;
  final Money pricePerKg;
  final double minKg;
  final double stepKg;
  final int prepMinutes;
  final List<CounterOption> options;
  final int colorValue;

  /// Link to the catalog product so counter orders feed "Buy again".
  final String? catalogProductId;

  String name(bool arabic) => arabic ? nameAr : nameEn;
}

/// When the counter should start preparing the order.
enum PickupMode {
  /// Start now; ready in about the item's preparation time.
  asap,

  /// Ready at a chosen time.
  scheduled,

  /// Start only when the customer checks in at the store (entrance QR or
  /// "I'm here" button), so fresh meat doesn't wait on a shelf.
  onArrival,
}

enum CounterOrderStatus { placed, accepted, preparing, ready, collected, cancelled }

class CounterOrderLine {
  CounterOrderLine({
    required this.item,
    required this.requestedKg,
    required this.selections,
    this.note = '',
    this.actualKg,
  });

  final CounterItem item;
  final double requestedKg;

  /// option id -> index of the chosen value.
  final Map<String, int> selections;
  final String note;

  /// Filled in by the counter staff after weighing.
  double? actualKg;

  Money get estimatedPrice => item.pricePerKg * requestedKg;
  Money get finalPrice => item.pricePerKg * (actualKg ?? requestedKg);

  String describe(bool arabic) {
    final parts = <String>[];
    for (final o in item.options) {
      final i = selections[o.id];
      if (i != null) parts.add(o.choice(i, arabic));
    }
    if (note.trim().isNotEmpty) parts.add('"${note.trim()}"');
    return parts.join(' · ');
  }
}

class CounterOrder {
  CounterOrder({
    required this.id,
    required this.counter,
    required this.lines,
    required this.pickupMode,
    required this.createdAt,
    required this.paymentAuthId,
    required this.authorizedAmount,
    this.pickupAt,
    this.status = CounterOrderStatus.placed,
    this.checkedIn = false,
  });

  final String id;
  final CounterType counter;
  final List<CounterOrderLine> lines;
  final PickupMode pickupMode;
  final DateTime createdAt;
  final DateTime? pickupAt;

  /// Reference of the card pre-authorisation held at the payment gateway.
  final String paymentAuthId;

  /// Amount held on the card: estimate plus a weight buffer.
  final Money authorizedAmount;

  CounterOrderStatus status;
  bool checkedIn;

  /// Amount actually captured after weighing (null until ready).
  Money? capturedAmount;

  /// Short code shown on the customer's phone and printed on the bag label.
  String get pickupCode => id.substring(id.length - 4).toUpperCase();

  Money get estimatedTotal =>
      lines.fold(Money.zero, (sum, l) => sum + l.estimatedPrice);

  Money get finalTotal => lines.fold(Money.zero, (sum, l) => sum + l.finalPrice);

  bool get isActive =>
      status != CounterOrderStatus.collected && status != CounterOrderStatus.cancelled;

  /// Waiting for the customer to arrive before the counter starts cutting.
  bool get waitingForArrival =>
      pickupMode == PickupMode.onArrival && !checkedIn && status == CounterOrderStatus.placed;
}

/// Weight buffer held on the card above the estimate, because counter staff
/// rarely cut the exact weight. Anything unused is released at capture.
const double counterAuthBuffer = 0.15;

Money authorizationFor(Money estimate) => estimate * (1 + counterAuthBuffer);
