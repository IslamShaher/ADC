import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:provider/provider.dart';

import 'core/theme.dart';
import 'data/backend.dart';
import 'services/notifications.dart';
import 'services/payment.dart';
import 'state/cart.dart';
import 'state/catalog.dart';
import 'state/counter.dart';
import 'state/orders.dart';
import 'state/purchases.dart';
import 'state/session.dart';
import 'ui/account_screens.dart';
import 'ui/catalog_screens.dart';
import 'ui/common.dart';
import 'ui/counter_screens.dart';
import 'ui/home_screen.dart';
import 'ui/my_items_screens.dart';

/// Wires the models together. Swap [MockBackend] and [MockPaymentGateway]
/// for real implementations to talk to the server and the gateway.
class AppDependencies {
  AppDependencies({
    BackendApi? backend,
    PaymentGateway? gateway,
    bool simulateStaff = true,
    bool arabic = false,
  })  : backend = backend ?? MockBackend(),
        gateway = gateway ?? MockPaymentGateway() {
    session = SessionModel(this.backend, arabic: arabic);
    catalog = CatalogModel(this.backend);
    purchases = PurchasesModel(
      backend: this.backend,
      catalog: catalog,
      session: session,
      notifications: notifications,
    );
    counter = CounterModel(
      gateway: this.gateway,
      notifications: notifications,
      purchases: purchases,
      simulateStaff: simulateStaff,
    );
    orders = OrdersModel(gateway: this.gateway, cart: cart, purchases: purchases);
  }

  final BackendApi backend;
  final PaymentGateway gateway;
  final notifications = NotificationCenter();
  final cart = CartModel();
  late final SessionModel session;
  late final CatalogModel catalog;
  late final PurchasesModel purchases;
  late final CounterModel counter;
  late final OrdersModel orders;
}

class HypermarketApp extends StatelessWidget {
  const HypermarketApp({super.key, required this.deps});

  final AppDependencies deps;

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider.value(value: deps.session),
        ChangeNotifierProvider.value(value: deps.catalog),
        ChangeNotifierProvider.value(value: deps.cart),
        ChangeNotifierProvider.value(value: deps.purchases),
        ChangeNotifierProvider.value(value: deps.counter),
        ChangeNotifierProvider.value(value: deps.orders),
        ChangeNotifierProvider.value(value: deps.notifications),
      ],
      child: Consumer<SessionModel>(
        builder: (context, session, _) => MaterialApp(
          title: 'Hyper',
          debugShowCheckedModeBanner: false,
          theme: buildTheme(arabic: session.arabic),
          // Arabic switches the whole app to right-to-left.
          locale: Locale(session.arabic ? 'ar' : 'en'),
          supportedLocales: const [Locale('en'), Locale('ar')],
          localizationsDelegates: GlobalMaterialLocalizations.delegates,
          home: const Shell(),
        ),
      ),
    );
  }
}

/// Five tabs, as most grocery apps use: Home, Categories, Deli & butcher,
/// My items (buy again, receipts) and Account. The cart is in the header
/// and in a bar along the bottom of shopping screens.
class Shell extends StatefulWidget {
  const Shell({super.key});

  @override
  State<Shell> createState() => _ShellState();
}

class _ShellState extends State<Shell> {
  var _index = 0;
  NotificationCenter? _center;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final c = context.read<NotificationCenter>();
    if (_center != c) {
      _center?.removeListener(_onNotification);
      _center = c..addListener(_onNotification);
    }
  }

  @override
  void dispose() {
    _center?.removeListener(_onNotification);
    super.dispose();
  }

  /// Shows a banner for each new notification while the app is open. With
  /// the app closed, the same message arrives as a push notification.
  void _onNotification() {
    final n = _center?.latest;
    if (n == null || !mounted) return;
    _center!.consumeLatest();
    final ar = context.read<SessionModel>().arabic;
    final messenger = ScaffoldMessenger.of(context);
    messenger.hideCurrentSnackBar();
    messenger.showSnackBar(SnackBar(
      behavior: SnackBarBehavior.floating,
      duration: const Duration(seconds: 6),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(n.title(ar), style: const TextStyle(fontWeight: FontWeight.w800)),
          Text(n.body(ar)),
        ],
      ),
      action: n.orderId == null
          ? null
          : SnackBarAction(
              label: ar ? 'عرض' : 'View',
              onPressed: () => Navigator.of(context)
                  .push(MaterialPageRoute(builder: (_) => CounterOrderScreen(orderId: n.orderId!))),
            ),
    ));
  }

  @override
  Widget build(BuildContext context) {
    final catalog = context.watch<CatalogModel>();
    if (!catalog.loaded) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    final activeCounter = context.watch<CounterModel>().active.length;
    final pages = [
      HomeScreen(openTab: (i) => setState(() => _index = i)),
      const CategoriesScreen(),
      const CountersScreen(),
      const MyItemsScreen(),
      const AccountScreen(),
    ];
    return Scaffold(
      body: IndexedStack(index: _index, children: pages),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: [
          NavigationDestination(icon: const Icon(Icons.home_outlined), selectedIcon: const Icon(Icons.home), label: tr(context, 'Home', 'الرئيسية')),
          NavigationDestination(icon: const Icon(Icons.grid_view_outlined), selectedIcon: const Icon(Icons.grid_view), label: tr(context, 'Categories', 'الأقسام')),
          NavigationDestination(
            icon: Badge(isLabelVisible: activeCounter > 0, label: Text('$activeCounter'), child: const Icon(Icons.set_meal_outlined)),
            selectedIcon: const Icon(Icons.set_meal),
            label: tr(context, 'Butcher', 'الجزارة'),
          ),
          NavigationDestination(icon: const Icon(Icons.replay_outlined), selectedIcon: const Icon(Icons.replay), label: tr(context, 'My items', 'مشترياتي')),
          NavigationDestination(icon: const Icon(Icons.person_outline), selectedIcon: const Icon(Icons.person), label: tr(context, 'Account', 'حسابي')),
        ],
      ),
    );
  }
}
