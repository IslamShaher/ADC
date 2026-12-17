import 'package:flutter_test/flutter_test.dart';
import 'package:hypermarket_app/core/money.dart';
import 'package:hypermarket_app/data/seed.dart' as seed;
import 'package:hypermarket_app/models/purchase.dart';
import 'package:hypermarket_app/services/buy_again.dart';

void main() {
  final catalog = {for (final p in seed.products) p.id: p};
  final now = DateTime(2026, 12, 17, 12);
  const engine = BuyAgainEngine();

  Purchase trip(String id, DateTime date, Map<String, double> items) => Purchase(
        id: id,
        storeName: 'Test',
        date: date,
        source: PurchaseSource.posLinked,
        total: Money.zero,
        lines: [
          for (final e in items.entries)
            PurchaseLine(productId: e.key, quantity: e.value, lineTotal: catalog[e.key]!.price * e.value),
        ],
      );

  test('ranks frequently bought, due items above one-off purchases', () {
    final purchases = [
      for (var m = 1; m <= 4; m++) trip('m$m', now.subtract(Duration(days: 30 * m)), {'rice': 2, 'oil': 1}),
      trip('once', now.subtract(const Duration(days: 3)), {'nescafe': 1}),
    ];
    final ranked = engine.rank(purchases: purchases, catalog: catalog, now: now);

    expect(ranked.first.product.id, anyOf('rice', 'oil'));
    final rice = ranked.firstWhere((s) => s.product.id == 'rice');
    expect(rice.timesBought, 4);
    expect(rice.usualQuantity, 2);
    expect(rice.averageIntervalDays, closeTo(30, 0.1));
    expect(rice.dueInDays, 0); // last bought 30 days ago, every 30 days
    expect(rice.isDueSoon, isTrue);

    final coffee = ranked.firstWhere((s) => s.product.id == 'nescafe');
    expect(coffee.averageIntervalDays, isNull);
    expect(ranked.indexOf(coffee), greaterThan(ranked.indexOf(rice)));
  });

  test('counts a product once per trip even if scanned on two lines', () {
    final purchases = [
      Purchase(
        id: 'x',
        storeName: 'Test',
        date: now.subtract(const Duration(days: 2)),
        source: PurchaseSource.posLinked,
        total: Money.zero,
        lines: [
          PurchaseLine(productId: 'milk', quantity: 1, lineTotal: catalog['milk']!.price),
          PurchaseLine(productId: 'milk', quantity: 1, lineTotal: catalog['milk']!.price),
        ],
      ),
    ];
    final ranked = engine.rank(purchases: purchases, catalog: catalog, now: now);
    expect(ranked.single.timesBought, 1);
  });

  test('usual basket keeps repeat items due within a week', () {
    final history = seed.demoHistory(now);
    final ranked = engine.rank(purchases: history, catalog: catalog, now: now, limit: 50);
    final usual = engine.usualBasket(ranked);
    expect(usual, isNotEmpty);
    expect(usual.every((s) => s.timesBought >= 2 && s.dueInDays! <= 7), isTrue);
    // Weekly milk is always in the demo customer's usual basket.
    expect(usual.map((s) => s.product.id), contains('milk'));
  });

  test('ignores products no longer in the catalog', () {
    final purchases = [
      Purchase(
        id: 'old',
        storeName: 'Test',
        date: now,
        source: PurchaseSource.posLinked,
        total: Money.zero,
        lines: const [PurchaseLine(productId: 'discontinued', quantity: 1, lineTotal: Money.zero)],
      ),
    ];
    expect(engine.rank(purchases: purchases, catalog: catalog, now: now), isEmpty);
  });
}
