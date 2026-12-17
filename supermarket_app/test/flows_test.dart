import 'package:flutter_test/flutter_test.dart';
import 'package:hypermarket_app/app.dart';
import 'package:hypermarket_app/core/money.dart';
import 'package:hypermarket_app/data/backend.dart';
import 'package:hypermarket_app/data/seed.dart' as seed;
import 'package:hypermarket_app/models/counter.dart';
import 'package:hypermarket_app/models/purchase.dart';
import 'package:hypermarket_app/services/member_token.dart';
import 'package:hypermarket_app/services/payment.dart';
import 'package:hypermarket_app/services/receipt_qr.dart';

AppDependencies makeDeps() => AppDependencies(
      backend: MockBackend(latency: Duration.zero),
      gateway: MockPaymentGateway(latency: Duration.zero),
      simulateStaff: false,
    );

Future<void> signIn(AppDependencies d, String phone) async {
  await d.catalog.load();
  await d.session.requestOtp(phone);
  await d.session.verify(phone, '1234');
  await d.purchases.refresh();
}

void main() {
  group('Purchases saved under the phone number', () {
    test('till purchases made before installing the app appear at first sign-in', () async {
      final d = makeDeps();
      final backend = d.backend as MockBackend;
      await backend.posCheckout(
        memberTokenOrPhone: '01112223334',
        lines: [PurchaseLine(productId: 'rice', quantity: 2, lineTotal: Money.fromPounds(90))],
        storeName: 'Hyper Maadi',
      );

      await signIn(d, '01112223334');
      expect(d.purchases.purchases, hasLength(1));
      expect(d.purchases.purchases.single.source, PurchaseSource.posLinked);
      expect(d.purchases.suggestions.single.product.id, 'rice');
    });

    test('the demo number has six months of history and a usual basket', () async {
      final d = makeDeps();
      await signIn(d, seed.demoPhone);
      expect(d.purchases.purchases.length, 14);
      expect(d.purchases.usualBasket, isNotEmpty);
    });

    test('the member QR links a till basket to the signed-in customer', () async {
      final d = makeDeps();
      await signIn(d, '01234567890');
      final c = d.session.customer!;
      final code = MemberToken(customerId: c.id, deviceSecret: c.deviceSecret).generate(DateTime.now());
      final p = await d.purchases.simulateTillScan(code);
      expect(p, isNotNull);
      expect(d.purchases.purchases.single.id, p!.id);
      expect(d.notifications.items.first.titleEn, 'Receipt saved');
    });

    test('a receipt QR can be claimed once only', () async {
      final d = makeDeps();
      await signIn(d, '01234567890');
      final qr = ReceiptQrPayload.parse((d.backend as MockBackend).demoReceiptQr);
      final p = await d.purchases.claimQr(qr);
      expect(p.itemCount, 5);
      expect(() => d.purchases.claimQr(qr), throwsA(isA<BackendException>()));
    });

    test('a forged receipt QR is rejected', () async {
      final d = makeDeps();
      await signIn(d, '01234567890');
      final qr = ReceiptQrPayload.parse('HMR1|NC01|48213|202612171030|100|forged0000');
      expect(() => d.purchases.claimQr(qr), throwsA(isA<BackendException>()));
    });

    test('a photographed receipt is parsed, matched and saved', () async {
      final d = makeDeps();
      await signIn(d, '01234567890');
      final matches = d.purchases.readReceiptText(seed.sampleReceiptText);
      final saved = await d.purchases.saveReceiptPhoto(matches);
      expect(saved.itemCount, 6);
      expect(saved.source, PurchaseSource.receiptPhoto);
      expect(saved.total, Money.fromPounds(365));
    });
  });

  group('Counter orders', () {
    CounterOrderLine mince(double kg) {
      final item = seed.counterItems.firstWhere((i) => i.id == 'c_mince');
      return CounterOrderLine(item: item, requestedKg: kg, selections: {'fat': 2});
    }

    test('card: holds estimate + buffer, captures the weighed price, notifies', () async {
      final d = makeDeps();
      await signIn(d, '01234567890');
      final line = mince(1);
      d.counter.addToDraft(line);
      final order = await d.counter.placeOrder(CounterType.butcher, mode: PickupMode.asap, method: PayMethod.card);

      expect(order.estimatedTotal, Money.fromPounds(480));
      expect(order.authorizedAmount, Money.fromPounds(552)); // +15%
      expect(d.counter.draft[CounterType.butcher], isEmpty);

      d.counter.accept(order);
      d.counter.startPreparing(order);
      await d.counter.markReady(order, weights: {line: 1.08});
      expect(order.status, CounterOrderStatus.ready);
      expect(order.capturedAmount, Money.fromPounds(518.40));
      expect(d.notifications.latest!.titleEn, 'Your butcher order is ready');
      expect(d.notifications.latest!.bodyEn, contains(order.pickupCode));

      await d.counter.markCollected(order);
      expect(d.purchases.purchases.first.source, PurchaseSource.counterOrder);
      expect(d.purchases.purchases.first.lines.single.productId, 'beef_mince');
    });

    test('meeza / wallets are charged the estimate, then adjusted', () async {
      final d = makeDeps();
      await signIn(d, '01234567890');
      d.counter.addToDraft(mince(0.5));
      final order = await d.counter.placeOrder(CounterType.butcher, mode: PickupMode.asap, method: PayMethod.wallet);
      expect(order.authorizedAmount, Money.fromPounds(240));
    });

    test('"start when I arrive" waits for check-in', () async {
      final d = makeDeps();
      await signIn(d, '01234567890');
      d.counter.addToDraft(mince(0.75));
      final order = await d.counter.placeOrder(CounterType.butcher, mode: PickupMode.onArrival, method: PayMethod.card);
      expect(order.waitingForArrival, isTrue);
      d.counter.checkIn(order);
      expect(order.waitingForArrival, isFalse);
      expect(d.notifications.latest!.titleEn, 'We started your order');
    });

    test('cancelling releases the payment', () async {
      final d = makeDeps();
      await signIn(d, '01234567890');
      d.counter.addToDraft(mince(0.5));
      final order = await d.counter.placeOrder(CounterType.butcher, mode: PickupMode.asap, method: PayMethod.card);
      await d.counter.cancel(order);
      expect(order.status, CounterOrderStatus.cancelled);
      expect((d.gateway as MockPaymentGateway).log.last, endsWith('void'));
    });
  });
}
