import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/product.dart';
import '../state/catalog.dart';
import '../state/purchases.dart';
import 'common.dart';

class CategoriesScreen extends StatelessWidget {
  const CategoriesScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final catalog = context.watch<CatalogModel>();
    return Scaffold(
      appBar: AppBar(
        title: Text(tr(context, 'Categories', 'الأقسام')),
        actions: [
          IconButton(
            tooltip: tr(context, 'Search', 'بحث'),
            onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const SearchScreen())),
            icon: const Icon(Icons.search),
          ),
          const CartButton(),
        ],
      ),
      body: GridView.builder(
        padding: const EdgeInsets.all(16),
        gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
          maxCrossAxisExtent: 180,
          mainAxisSpacing: 12,
          crossAxisSpacing: 12,
          childAspectRatio: 1.1,
        ),
        itemCount: catalog.categories.length,
        itemBuilder: (context, i) {
          final c = catalog.categories[i];
          final count = catalog.inCategory(c.id).length;
          return Material(
            color: Color(c.colorValue),
            borderRadius: BorderRadius.circular(16),
            child: InkWell(
              borderRadius: BorderRadius.circular(16),
              onTap: () =>
                  Navigator.of(context).push(MaterialPageRoute(builder: (_) => ProductListScreen(category: c))),
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(categoryIcon(c.id), size: 32, color: Colors.black87),
                    const Spacer(),
                    Text(c.name(isArabic(context)),
                        style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16, color: Colors.black87)),
                    Text(tr(context, '$count products', '$count منتج'),
                        style: const TextStyle(color: Colors.black54)),
                  ],
                ),
              ),
            ),
          );
        },
      ),
      bottomNavigationBar: const CartBar(),
    );
  }
}

class ProductListScreen extends StatelessWidget {
  const ProductListScreen({super.key, required this.category});

  final Category category;

  @override
  Widget build(BuildContext context) {
    final items = context.watch<CatalogModel>().inCategory(category.id);
    return Scaffold(
      appBar: AppBar(title: Text(category.name(isArabic(context))), actions: const [CartButton()]),
      body: ProductGrid(items),
      bottomNavigationBar: const CartBar(),
    );
  }
}

class ProductGrid extends StatelessWidget {
  const ProductGrid(this.items, {super.key});

  final List<Product> items;

  @override
  Widget build(BuildContext context) {
    return GridView.builder(
      padding: const EdgeInsets.all(12),
      gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
        maxCrossAxisExtent: 200,
        mainAxisExtent: 250,
        mainAxisSpacing: 10,
        crossAxisSpacing: 10,
      ),
      itemCount: items.length,
      itemBuilder: (_, i) => ProductCard(items[i]),
    );
  }
}

/// Image, name, size, price (with the old price on offers) and an add
/// button that becomes a stepper, as in most grocery apps.
class ProductCard extends StatelessWidget {
  const ProductCard(this.product, {super.key});

  final Product product;

  @override
  Widget build(BuildContext context) {
    final ar = isArabic(context);
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => ProductDetailScreen(product))),
        child: Padding(
          padding: const EdgeInsets.all(10),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(child: ProductImage(product, size: 84)),
              const SizedBox(height: 8),
              // Name and size take whatever height is left, so long names
              // or large text settings never push the button out of the card.
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Flexible(
                      child: Text(product.name(ar), maxLines: 2, overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontWeight: FontWeight.w600)),
                    ),
                    Text(
                      product.soldBy == SoldBy.weight ? tr(context, 'Sold by weight', 'بالوزن') : product.sizeLabel,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
              ),
              PriceLine(product),
              const SizedBox(height: 6),
              SizedBox(width: double.infinity, child: Center(child: AddToCart(product))),
            ],
          ),
        ),
      ),
    );
  }
}

class ProductDetailScreen extends StatelessWidget {
  const ProductDetailScreen(this.product, {super.key});

  final Product product;

  @override
  Widget build(BuildContext context) {
    final ar = isArabic(context);
    final history = context.watch<PurchasesModel>();
    final match = history.suggestions.where((s) => s.product.id == product.id);
    final mine = match.isEmpty ? null : match.first;
    return Scaffold(
      appBar: AppBar(actions: const [CartButton()]),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Center(child: ProductImage(product, size: 200)),
          const SizedBox(height: 16),
          Text(product.name(ar), style: Theme.of(context).textTheme.headlineSmall!.copyWith(fontWeight: FontWeight.w700)),
          Text(product.soldBy == SoldBy.weight ? tr(context, 'Price per kg, weighed in store', 'السعر للكيلو، بيتوزن في الفرع') : product.sizeLabel),
          const SizedBox(height: 12),
          PriceLine(product, big: true),
          if (mine != null) ...[
            const SizedBox(height: 16),
            Card(
              child: ListTile(
                leading: const Icon(Icons.history),
                title: Text(tr(context, 'You bought this ${mine.timesBought} times', 'اشتريته ${mine.timesBought} مرات')),
                subtitle: Text(mine.averageIntervalDays == null
                    ? tr(context, 'Usually ${qtyLabel(context, product, mine.usualQuantity)}', 'عادةً ${qtyLabel(context, product, mine.usualQuantity)}')
                    : tr(context, 'About every ${mine.averageIntervalDays!.round()} days', 'تقريباً كل ${mine.averageIntervalDays!.round()} يوم')),
              ),
            ),
          ],
          const SizedBox(height: 16),
          Text(tr(context, 'Barcode ${product.barcode}', 'باركود ${product.barcode}'),
              style: Theme.of(context).textTheme.bodySmall),
        ],
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(padding: const EdgeInsets.all(12), child: Center(heightFactor: 1, child: AddToCart(product))),
      ),
    );
  }
}

class SearchScreen extends StatefulWidget {
  const SearchScreen({super.key});

  @override
  State<SearchScreen> createState() => _SearchScreenState();
}

class _SearchScreenState extends State<SearchScreen> {
  final _ctrl = TextEditingController();

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final results = context.watch<CatalogModel>().search(_ctrl.text);
    return Scaffold(
      appBar: AppBar(
        title: TextField(
          controller: _ctrl,
          autofocus: true,
          onChanged: (_) => setState(() {}),
          decoration: InputDecoration(
            hintText: tr(context, 'Milk, رز, oil…', 'لبن، rice، زيت…'),
            border: InputBorder.none,
            filled: false,
          ),
        ),
        actions: const [CartButton()],
      ),
      body: _ctrl.text.trim().isEmpty
          ? Center(child: Text(tr(context, 'Search in English or Arabic', 'ابحث بالعربي أو بالإنجليزي')))
          : results.isEmpty
              ? Center(child: Text(tr(context, 'No products found', 'مفيش منتجات')))
              : ProductGrid(results),
      bottomNavigationBar: const CartBar(),
    );
  }
}
