import 'package:flutter/material.dart';

import 'app.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final deps = AppDependencies();
  runApp(HypermarketApp(deps: deps));
  await deps.catalog.load();
}
