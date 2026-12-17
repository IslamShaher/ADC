import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/money.dart';
import '../core/theme.dart';
import '../data/backend.dart';
import '../models/product.dart';
import '../state/cart.dart';
import '../state/session.dart';
import 'cart_checkout.dart';

/// Picks the English or Arabic string for the current language.
///
/// The prototype keeps strings next to the widgets that use them so both
/// languages can be read together; a production build would move them to
/// ARB files with flutter_localizations.
String tr(BuildContext context, String en, String ar) =>
    context.watch<SessionModel>().arabic ? ar : en;

/// "1 item", "3 items" / "صنف واحد", "3 أصناف".
String itemsLabel(BuildContext context, int n) => isArabic(context)
    ? (n == 1 ? 'صنف واحد' : n == 2 ? 'صنفين' : n <= 10 ? '$n أصناف' : '$n صنف')
    : (n == 1 ? '1 item' : '$n items');

bool isArabic(BuildContext context) => context.watch<SessionModel>().arabic;

String money(BuildContext context, Money m) => m.format(arabic: isArabic(context));

String qtyLabel(BuildContext context, Product p, double q) {
  if (p.soldBy == SoldBy.weight) {
    final kg = q == q.roundToDouble() ? q.toStringAsFixed(0) : q.toStringAsFixed(q * 4 == (q * 4).roundToDouble() ? 2 : 3);
    return tr(context, '$kg kg', '$kg كجم');
  }
  final n = q.round();
  return tr(context, '× $n', '× $n');
}

IconData categoryIcon(String id) => switch (id) {
      'fresh' => Icons.eco,
      'dairy' => Icons.egg_alt,
      'bakery' => Icons.bakery_dining,
      'meat' => Icons.set_meal,
      'pantry' => Icons.rice_bowl,
      'drinks' => Icons.local_drink,
      'snacks' => Icons.cookie,
      'home' => Icons.cleaning_services,
      'baby' => Icons.child_friendly,
      _ => Icons.shopping_basket,
    };

/// Placeholder product picture: a coloured tile with the category icon and
/// initials. Real builds load images from the catalog CDN.
class ProductImage extends StatelessWidget {
  const ProductImage(this.product, {super.key, this.size = 72});

  final Product product;
  final double size;

  @override
  Widget build(BuildContext context) {
    final base = Color(product.colorValue);
    final onBase = base.computeLuminance() > 0.5 ? Colors.black87 : Colors.white;
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color.lerp(base, Colors.white, 0.25)!, base],
        ),
        borderRadius: BorderRadius.circular(size * 0.18),
      ),
      child: Stack(
        alignment: Alignment.center,
        children: [
          Icon(categoryIcon(product.categoryId), size: size * 0.42, color: onBase.withValues(alpha: 0.85)),
          PositionedDirectional(
            bottom: size * 0.06,
            end: size * 0.08,
            child: Text(
              product.initials,
              style: TextStyle(fontSize: size * 0.15, fontWeight: FontWeight.w700, color: onBase),
            ),
          ),
        ],
      ),
    );
  }
}

class PriceLine extends StatelessWidget {
  const PriceLine(this.product, {super.key, this.big = false});

  final Product product;
  final bool big;

  @override
  Widget build(BuildContext context) {
    final style = (big ? Theme.of(context).textTheme.titleLarge : Theme.of(context).textTheme.titleSmall)!
        .copyWith(fontWeight: FontWeight.w700, color: product.onOffer ? Brand.orange : null);
    final perKg = product.soldBy == SoldBy.weight ? tr(context, ' / kg', ' / كجم') : '';
    return Wrap(
      crossAxisAlignment: WrapCrossAlignment.end,
      spacing: 6,
      children: [
        Text('${money(context, product.price)}$perKg', style: style),
        if (product.onOffer)
          Text(
            money(context, product.wasPrice!),
            style: Theme.of(context).textTheme.bodySmall!.copyWith(decoration: TextDecoration.lineThrough),
          ),
      ],
    );
  }
}

/// "Add" button that turns into a − qty + stepper once the item is in the cart.
class AddToCart extends StatelessWidget {
  const AddToCart(this.product, {super.key, this.compact = false});

  final Product product;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final cart = context.watch<CartModel>();
    final q = cart.quantityOf(product.id);
    if (q == 0) {
      return compact
          ? IconButton.filled(
              tooltip: tr(context, 'Add', 'أضف'),
              // List tiles tint trailing icons; keep the + readable.
              color: Theme.of(context).colorScheme.onPrimary,
              onPressed: () => cart.add(product),
              icon: const Icon(Icons.add),
            )
          : FilledButton.icon(
              onPressed: () => cart.add(product),
              icon: const Icon(Icons.add, size: 18),
              label: Text(tr(context, 'Add', 'أضف')),
            );
    }
    final scheme = Theme.of(context).colorScheme;
    return Container(
      decoration: BoxDecoration(color: scheme.primary, borderRadius: BorderRadius.circular(24)),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          IconButton(
            tooltip: tr(context, 'Less', 'أقل'),
            color: scheme.onPrimary,
            onPressed: () => cart.decrement(product),
            icon: Icon(q <= CartModel.stepFor(product) ? Icons.delete_outline : Icons.remove),
          ),
          Text(qtyLabel(context, product, q).replaceAll('× ', ''),
              style: TextStyle(color: scheme.onPrimary, fontWeight: FontWeight.w700)),
          IconButton(
            tooltip: tr(context, 'More', 'أكثر'),
            color: scheme.onPrimary,
            onPressed: () => cart.add(product),
            icon: const Icon(Icons.add),
          ),
        ],
      ),
    );
  }
}

class CartButton extends StatelessWidget {
  const CartButton({super.key});

  @override
  Widget build(BuildContext context) {
    final count = context.watch<CartModel>().count;
    return IconButton(
      tooltip: tr(context, 'Cart', 'السلة'),
      onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CartScreen())),
      icon: Badge(
        isLabelVisible: count > 0,
        label: Text('$count'),
        child: const Icon(Icons.shopping_cart_outlined),
      ),
    );
  }
}

/// Bar pinned to the bottom of shopping screens while the cart has items.
class CartBar extends StatelessWidget {
  const CartBar({super.key});

  @override
  Widget build(BuildContext context) {
    final cart = context.watch<CartModel>();
    if (cart.isEmpty) return const SizedBox.shrink();
    return SafeArea(
      top: false,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(12, 0, 12, 8),
        child: FilledButton(
          onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CartScreen())),
          child: Row(
            children: [
              const Icon(Icons.shopping_cart),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  '${itemsLabel(context, cart.count)} · ${tr(context, 'View cart', 'عرض السلة')}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              const SizedBox(width: 8),
              Text(money(context, cart.subtotal), style: const TextStyle(fontWeight: FontWeight.w700)),
            ],
          ),
        ),
      ),
    );
  }
}

class SectionTitle extends StatelessWidget {
  const SectionTitle(this.text, {super.key, this.action, this.onAction});

  final String text;
  final String? action;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 20, 8, 8),
      child: Row(
        children: [
          Expanded(child: Text(text, style: Theme.of(context).textTheme.titleMedium!.copyWith(fontWeight: FontWeight.w700))),
          if (action != null) TextButton(onPressed: onAction, child: Text(action!)),
        ],
      ),
    );
  }
}

void showError(BuildContext context, Object error) {
  final ar = context.read<SessionModel>().arabic;
  final text = error is BackendException ? error.message(ar) : '$error';
  ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));
}

void showInfo(BuildContext context, String text) =>
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));
