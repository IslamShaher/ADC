import '../core/money.dart';

/// Ways to pay. Whether a method can hold money and charge the exact amount
/// later decides how counter orders sold by weight are paid.
enum PayMethod {
  card('Card (Visa / Mastercard)', 'كارت (فيزا / ماستركارد)', supportsPreAuth: true),
  meeza('Meeza / mada card', 'كارت ميزة / مدى', supportsPreAuth: false),
  wallet('Mobile wallet / InstaPay', 'محفظة / إنستاباي', supportsPreAuth: false),
  cashAtCounter('Cash at the counter', 'كاش عند الاستلام', supportsPreAuth: false);

  const PayMethod(this.labelEn, this.labelAr, {required this.supportsPreAuth});

  final String labelEn;
  final String labelAr;

  /// Visa/Mastercard support authorise-then-capture on gateways such as
  /// Geidea, HyperPay, Paymob and PayTabs. Local schemes (meeza, mada) and
  /// push payments (InstaPay, wallets) are charged immediately instead.
  final bool supportsPreAuth;

  String label(bool arabic) => arabic ? labelAr : labelEn;
}

/// How a counter order sold by weight is settled after weighing.
enum SettlementPlan {
  /// Hold estimate + buffer, capture the weighed amount, release the rest.
  holdThenCapture,

  /// Charge the estimate now, refund or charge the difference after weighing.
  chargeThenAdjust,

  /// Nothing charged in the app; customer pays the weighed price at the counter.
  payAtCounter,
}

SettlementPlan settlementFor(PayMethod m) {
  if (m == PayMethod.cashAtCounter) return SettlementPlan.payAtCounter;
  return m.supportsPreAuth ? SettlementPlan.holdThenCapture : SettlementPlan.chargeThenAdjust;
}

class PaymentResult {
  const PaymentResult({required this.reference, required this.amount, required this.plan});

  final String reference;
  final Money amount;
  final SettlementPlan plan;
}

class Adjustment {
  const Adjustment({required this.charged, required this.refunded});

  final Money charged;
  final Money refunded;
}

/// Gateway port. A production build implements this with Paymob, Geidea,
/// HyperPay, PayTabs or Checkout.com through the backend (card data never
/// passes through our own servers: the gateway's hosted fields or SDK
/// collect it and return a token).
abstract class PaymentGateway {
  Future<PaymentResult> pay(Money amount, PayMethod method, {required String orderRef});

  /// Settles after weighing; returns what was finally taken and returned.
  Future<Adjustment> settle(PaymentResult payment, Money finalAmount);

  Future<void> cancel(PaymentResult payment);
}

class MockPaymentGateway implements PaymentGateway {
  MockPaymentGateway({this.latency = const Duration(milliseconds: 600)});

  final Duration latency;
  final log = <String>[];
  var _seq = 1000;

  @override
  Future<PaymentResult> pay(Money amount, PayMethod method, {required String orderRef}) async {
    await Future<void>.delayed(latency);
    final plan = settlementFor(method);
    final ref = 'PAY-${_seq++}';
    log.add('$ref ${plan.name} ${amount.piasters} for $orderRef via ${method.name}');
    return PaymentResult(
      reference: ref,
      amount: plan == SettlementPlan.payAtCounter ? Money.zero : amount,
      plan: plan,
    );
  }

  @override
  Future<Adjustment> settle(PaymentResult payment, Money finalAmount) async {
    switch (payment.plan) {
      case SettlementPlan.holdThenCapture:
        // Capture up to the hold; anything above needs a second charge.
        final captured = finalAmount < payment.amount ? finalAmount : payment.amount;
        final extra = finalAmount - captured;
        log.add('${payment.reference} capture ${captured.piasters} extra ${extra.piasters}');
        return Adjustment(charged: finalAmount, refunded: Money.zero);
      case SettlementPlan.chargeThenAdjust:
        final diff = finalAmount - payment.amount;
        log.add('${payment.reference} adjust ${diff.piasters}');
        return diff > Money.zero
            ? Adjustment(charged: finalAmount, refunded: Money.zero)
            : Adjustment(charged: finalAmount, refunded: Money.zero - diff);
      case SettlementPlan.payAtCounter:
        return const Adjustment(charged: Money.zero, refunded: Money.zero);
    }
  }

  @override
  Future<void> cancel(PaymentResult payment) async {
    log.add('${payment.reference} void');
  }
}
