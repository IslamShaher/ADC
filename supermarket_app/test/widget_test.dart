import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:hypermarket_app/app.dart';
import 'package:hypermarket_app/data/backend.dart';
import 'package:hypermarket_app/data/seed.dart' as seed;
import 'package:hypermarket_app/services/payment.dart';

void main() {
  Future<AppDependencies> pumpApp(WidgetTester tester, {bool arabic = false}) async {
    tester.view.physicalSize = const Size(1080, 2400);
    tester.view.devicePixelRatio = 2.6;
    addTearDown(tester.view.reset);
    final deps = AppDependencies(
      backend: MockBackend(latency: Duration.zero),
      gateway: MockPaymentGateway(latency: Duration.zero),
      simulateStaff: false,
      arabic: arabic,
    );
    await tester.pumpWidget(HypermarketApp(deps: deps));
    await tester.runAsync(deps.catalog.load);
    await tester.pumpAndSettle();
    return deps;
  }

  testWidgets('signed out: the banner invites the customer to sign in', (tester) async {
    await pumpApp(tester);
    expect(find.text('Your store purchases are waiting'), findsOneWidget);
    expect(find.text('Sign in with my number'), findsOneWidget);
    expect(find.text('Skip the butcher and deli queue'), findsOneWidget);
  });

  testWidgets('signed in: "Buy again" sits at the top and fills the cart', (tester) async {
    final deps = await pumpApp(tester);
    await tester.runAsync(() async {
      await deps.session.verify(seed.demoPhone, '1234');
      await deps.purchases.refresh();
    });
    await tester.pumpAndSettle();

    expect(find.text('Buy again'), findsWidgets);
    expect(find.text('Add usual basket'), findsOneWidget);
    expect(deps.cart.isEmpty, isTrue);

    await tester.tap(find.text('Add usual basket'));
    await tester.pumpAndSettle();
    expect(deps.cart.count, deps.purchases.usualBasket.length);
    expect(find.textContaining('View cart'), findsOneWidget);
  });

  testWidgets('Arabic switches the app to right-to-left', (tester) async {
    await pumpApp(tester, arabic: true);
    expect(find.text('مشترياتك من الفرع مستنياك'), findsOneWidget);
    final dir = Directionality.of(tester.element(find.text('مشترياتك من الفرع مستنياك')));
    expect(dir, TextDirection.rtl);
  });

  testWidgets('deli and butcher tab lists counter items', (tester) async {
    await pumpApp(tester);
    await tester.tap(find.text('Butcher').first);
    await tester.pumpAndSettle();
    expect(find.text('Minced beef'), findsOneWidget);
    await tester.tap(find.text('Choose').first);
    await tester.pumpAndSettle();
    expect(find.text('Fat'), findsOneWidget);
    expect(find.textContaining('Add · about'), findsOneWidget);
  });
}
