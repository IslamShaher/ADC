import 'package:flutter/foundation.dart' hide Category;

import '../data/backend.dart';
import '../models/counter.dart';
import '../models/product.dart';
import '../services/text_normalizer.dart';

class CatalogModel extends ChangeNotifier {
  CatalogModel(this.backend);

  final BackendApi backend;
  List<Category> categories = [];
  List<Product> products = [];
  List<CounterItem> counterItems = [];
  Map<String, Product> byId = {};
  bool loaded = false;

  Future<void> load() async {
    final results = await Future.wait([backend.categories(), backend.products(), backend.counterItems()]);
    categories = results[0] as List<Category>;
    products = results[1] as List<Product>;
    counterItems = results[2] as List<CounterItem>;
    byId = {for (final p in products) p.id: p};
    loaded = true;
    notifyListeners();
  }

  List<Product> inCategory(String id) => products.where((p) => p.categoryId == id).toList();

  List<Product> get offers => products.where((p) => p.onOffer).toList();

  List<CounterItem> counter(CounterType type) => counterItems.where((c) => c.counter == type).toList();

  /// Matches English or Arabic names, sizes and receipt aliases.
  List<Product> search(String query) {
    final q = TextNormalizer.tokens(query);
    if (q.isEmpty) return [];
    return products.where((p) {
      final hay = TextNormalizer.normalize('${p.nameEn} ${p.nameAr} ${p.sizeLabel} ${p.aliases.join(' ')}');
      return q.every(hay.contains);
    }).toList();
  }
}
