import '../core/money.dart';

/// How a product is sold: per piece, or by weight (price per kg).
enum SoldBy { piece, weight }

class Category {
  const Category({
    required this.id,
    required this.nameEn,
    required this.nameAr,
    required this.colorValue,
  });

  final String id;
  final String nameEn;
  final String nameAr;

  /// Tile colour; the icon is chosen in the UI from [id].
  final int colorValue;

  String name(bool arabic) => arabic ? nameAr : nameEn;
}

class Product {
  const Product({
    required this.id,
    required this.barcode,
    required this.nameEn,
    required this.nameAr,
    required this.categoryId,
    required this.price,
    this.wasPrice,
    this.sizeLabel = '',
    this.soldBy = SoldBy.piece,
    this.colorValue = 0xFFE0E0E0,
    this.aliases = const [],
  });

  final String id;

  /// EAN/GTIN or the store's internal PLU. Used to match POS lines.
  final String barcode;
  final String nameEn;
  final String nameAr;
  final String categoryId;

  /// Price per piece, or per kg when [soldBy] is [SoldBy.weight].
  final Money price;
  final Money? wasPrice;
  final String sizeLabel;
  final SoldBy soldBy;
  final int colorValue;

  /// Short names that appear on printed receipts (e.g. "JUHAYNA MLK 1L").
  final List<String> aliases;

  String name(bool arabic) => arabic ? nameAr : nameEn;

  bool get onOffer => wasPrice != null && wasPrice! > price;

  String get initials {
    final parts = nameEn.split(' ').where((p) => p.isNotEmpty).toList();
    if (parts.isEmpty) return '?';
    if (parts.length == 1) return parts.first.substring(0, 1).toUpperCase();
    return (parts[0][0] + parts[1][0]).toUpperCase();
  }
}
