// Sample data for the prototype. Prices are illustrative, not real.
import '../core/money.dart';
import '../models/counter.dart';
import '../models/product.dart';
import '../models/purchase.dart';

const demoPhone = '01001234567';

const categories = <Category>[
  Category(id: 'fresh', nameEn: 'Fruit & veg', nameAr: 'خضار وفاكهة', colorValue: 0xFFDDF2D1),
  Category(id: 'dairy', nameEn: 'Dairy & eggs', nameAr: 'ألبان وبيض', colorValue: 0xFFE3F0FB),
  Category(id: 'bakery', nameEn: 'Bakery', nameAr: 'مخبوزات', colorValue: 0xFFF8E6CF),
  Category(id: 'meat', nameEn: 'Meat & poultry', nameAr: 'لحوم ودواجن', colorValue: 0xFFFADADD),
  Category(id: 'pantry', nameEn: 'Rice, oil & pantry', nameAr: 'أرز وزيت وبقالة', colorValue: 0xFFF3EBD3),
  Category(id: 'drinks', nameEn: 'Drinks', nameAr: 'مشروبات', colorValue: 0xFFD9F1F1),
  Category(id: 'snacks', nameEn: 'Snacks', nameAr: 'سناكس', colorValue: 0xFFFFF1C9),
  Category(id: 'home', nameEn: 'Cleaning & home', nameAr: 'منظفات وبيت', colorValue: 0xFFE7E3F7),
  Category(id: 'baby', nameEn: 'Baby', nameAr: 'أطفال', colorValue: 0xFFFDE2EF),
];

Product _p(String id, String barcode, String en, String ar, String cat, num price,
        {num? was, String size = '', SoldBy by = SoldBy.piece, int color = 0xFFE0E0E0, List<String> aliases = const []}) =>
    Product(
      id: id,
      barcode: barcode,
      nameEn: en,
      nameAr: ar,
      categoryId: cat,
      price: Money.fromPounds(price),
      wasPrice: was == null ? null : Money.fromPounds(was),
      sizeLabel: size,
      soldBy: by,
      colorValue: color,
      aliases: aliases,
    );

final products = <Product>[
  _p('tomatoes', '2000001', 'Tomatoes', 'طماطم', 'fresh', 18, by: SoldBy.weight, color: 0xFFE53935, aliases: ['TOMATO KG', 'TOMATOES']),
  _p('potatoes', '2000002', 'Potatoes', 'بطاطس', 'fresh', 15, by: SoldBy.weight, color: 0xFFC8A165, aliases: ['POTATO KG']),
  _p('bananas', '2000003', 'Bananas', 'موز', 'fresh', 32, by: SoldBy.weight, color: 0xFFFDD835, aliases: ['BANANA KG']),
  _p('cucumbers', '2000004', 'Cucumbers', 'خيار', 'fresh', 20, by: SoldBy.weight, color: 0xFF7CB342, aliases: ['CUCUMBER KG']),
  _p('onions', '2000005', 'Red onions', 'بصل أحمر', 'fresh', 14, by: SoldBy.weight, color: 0xFF8E244D, aliases: ['ONION RED KG']),
  _p('milk', '6223001360013', 'Juhayna full cream milk', 'لبن جهينة كامل الدسم', 'dairy', 42, size: '1 L', color: 0xFF1E88E5, aliases: ['JUHAYNA MLK 1L', 'JUH MILK FC 1L']),
  _p('cheese', '6223000500016', 'Domty white cheese', 'جبنة دومتي بيضاء', 'dairy', 68, was: 75, size: '500 g', color: 0xFF26A69A, aliases: ['DOMTY WHT CHS 500G']),
  _p('yogurt', '6223001360105', 'Juhayna plain yogurt', 'زبادي جهينة', 'dairy', 9.5, size: '105 g', color: 0xFF90CAF9, aliases: ['JUH YOGURT 105G']),
  _p('eggs', '2000010', 'White eggs, 30 pieces', 'بيض أبيض ٣٠ بيضة', 'dairy', 175, size: '30 pcs', color: 0xFFFFE0B2, aliases: ['EGGS WHITE 30']),
  _p('butter', '3228020000123', 'Président butter', 'زبدة بريزيدون', 'dairy', 140, size: '200 g', color: 0xFFFFCA28, aliases: ['PRESIDENT BUTTER 200G']),
  _p('toast', '6224000400017', 'Fino toast bread', 'عيش توست فينو', 'bakery', 32, size: '500 g', color: 0xFFD7A86E, aliases: ['FINO TOAST']),
  _p('croissant', '6224008040012', 'Molto chocolate croissant', 'مولتو كرواسون شوكولاتة', 'bakery', 12, size: '1 pc', color: 0xFF6D4C41, aliases: ['MOLTO CHOC']),
  _p('chicken', '2000020', 'Koki whole chicken', 'فراخ كوكي كاملة', 'meat', 120, by: SoldBy.weight, color: 0xFFFFAB91, aliases: ['KOKI CHICKEN KG']),
  _p('beef_mince', '2000021', 'Minced beef', 'لحم مفروم', 'meat', 480, by: SoldBy.weight, color: 0xFFC62828, aliases: ['BEEF MINCE KG']),
  _p('roumy', '2000022', 'Roumy cheese', 'جبنة رومي', 'dairy', 420, by: SoldBy.weight, color: 0xFFFFB74D, aliases: ['ROUMY CHEESE KG']),
  _p('rice', '6221007012345', 'Al Doha Egyptian rice', 'أرز الضحى مصري', 'pantry', 45, size: '1 kg', color: 0xFFF5F5F5, aliases: ['RICE DOHA 1KG', 'DOHA RICE 1K']),
  _p('oil', '6221031001607', 'Crystal sunflower oil', 'زيت كريستال عباد الشمس', 'pantry', 140, was: 155, size: '1.6 L', color: 0xFFFBC02D, aliases: ['CRYSTAL OIL 1.6L', 'CRYSTAL SUNFL OIL']),
  _p('sugar', '2000030', 'White sugar', 'سكر أبيض', 'pantry', 38, size: '1 kg', color: 0xFFECEFF1, aliases: ['SUGAR 1KG', 'SUGAR WHITE 1K']),
  _p('pasta', '6221043000416', 'Regina penne', 'مكرونة ريجينا قلم', 'pantry', 22, size: '400 g', color: 0xFFFFD54F, aliases: ['REGINA PENNE 400G']),
  _p('tea', '6221155000100', 'Lipton yellow label tea, 100 bags', 'شاي ليبتون ١٠٠ فتلة', 'pantry', 110, size: '100 bags', color: 0xFFFFEB3B, aliases: ['LIPTON YL 100']),
  _p('tuna', '6221034001409', 'Sunshine tuna chunks', 'تونة صن شاين قطع', 'pantry', 65, size: '140 g', color: 0xFF4FC3F7, aliases: ['SUNSHINE TUNA 140G']),
  _p('beans', '6221034004004', 'Americana fava beans', 'فول أمريكانا', 'pantry', 24, size: '400 g', color: 0xFF8D6E63, aliases: ['AMERICANA FOUL 400G']),
  _p('water', '6223000000156', 'Nestlé Pure Life water, 6 × 1.5 L', 'مياه نستله ٦ × ١٫٥ لتر', 'drinks', 60, size: '6 × 1.5 L', color: 0xFF81D4FA, aliases: ['NESTLE WATER 6X1.5']),
  _p('pepsi', '6223001100013', 'Pepsi', 'بيبسي', 'drinks', 25, size: '1 L', color: 0xFF1565C0, aliases: ['PEPSI 1L']),
  _p('nescafe', '7613036000955', 'Nescafé Classic', 'نسكافيه كلاسيك', 'drinks', 160, was: 175, size: '95 g', color: 0xFF5D4037, aliases: ['NESCAFE CLASSIC 95G']),
  _p('chipsy', '6221024000070', 'Chipsy salt', 'شيبسي ملح', 'snacks', 15, size: '70 g', color: 0xFFFFC107, aliases: ['CHIPSY SALT 70G']),
  _p('todo', '6224008050011', 'Todo cake', 'كيك تودو', 'snacks', 10, size: '1 pc', color: 0xFFAB47BC, aliases: ['TODO CAKE']),
  _p('detergent', '8001090002500', 'Ariel automatic powder', 'أريال أوتوماتيك', 'home', 330, was: 365, size: '2.5 kg', color: 0xFF2E7D32, aliases: ['ARIEL AUTO 2.5KG']),
  _p('dish', '8001090001008', 'Fairy dishwashing liquid', 'سائل فيري للأطباق', 'home', 95, size: '1 L', color: 0xFF66BB6A, aliases: ['FAIRY 1L']),
  _p('tissues', '6224000700018', 'Fine toilet tissue, 6 rolls', 'مناديل فاين ٦ رول', 'home', 85, size: '6 rolls', color: 0xFFB0BEC5, aliases: ['FINE TISSUE 6R']),
  _p('diapers', '8001090006401', 'Pampers size 4, 64 pieces', 'بامبرز مقاس ٤، ٦٤ قطعة', 'baby', 640, size: '64 pcs', color: 0xFF4DB6AC, aliases: ['PAMPERS S4 64']),
  _p('wipes', '8001090000643', 'Pampers baby wipes', 'مناديل مبللة بامبرز', 'baby', 75, size: '64 wipes', color: 0xFF80CBC4, aliases: ['PAMPERS WIPES 64']),
];

const _pack = CounterOption(
  id: 'pack',
  labelEn: 'Packing',
  labelAr: 'التغليف',
  choicesEn: ['Tray', 'Vacuum packed'],
  choicesAr: ['طبق', 'تفريغ هواء'],
);
const _slice = CounterOption(
  id: 'slice',
  labelEn: 'Slicing',
  labelAr: 'التقطيع',
  choicesEn: ['Thin slices', 'Medium slices', 'Thick slices', 'One piece'],
  choicesAr: ['شرائح رفيعة', 'شرائح متوسطة', 'شرائح سميكة', 'قطعة واحدة'],
);

final counterItems = <CounterItem>[
  CounterItem(
    id: 'c_mince', counter: CounterType.butcher, nameEn: 'Minced beef', nameAr: 'لحم مفروم',
    pricePerKg: Money.fromPounds(480), minKg: 0.5, stepKg: 0.25, prepMinutes: 15, colorValue: 0xFFC62828,
    catalogProductId: 'beef_mince',
    options: const [
      CounterOption(id: 'fat', labelEn: 'Fat', labelAr: 'نسبة الدهن', choicesEn: ['5%', '10%', '15%', '20%'], choicesAr: ['٥٪', '١٠٪', '١٥٪', '٢٠٪']),
      CounterOption(id: 'grind', labelEn: 'Grind', labelAr: 'الفرم', choicesEn: ['Once', 'Twice'], choicesAr: ['مرة', 'مرتين']),
      CounterOption(id: 'spice', labelEn: 'Spices', labelAr: 'التتبيل', choicesEn: ['None', 'Kofta spices', 'Hawawshi spices'], choicesAr: ['بدون', 'تتبيلة كفتة', 'تتبيلة حواوشي']),
      _pack,
    ],
  ),
  CounterItem(
    id: 'c_cubes', counter: CounterType.butcher, nameEn: 'Beef cubes for stew', nameAr: 'لحم مكعبات للطبيخ',
    pricePerKg: Money.fromPounds(470), minKg: 0.5, stepKg: 0.25, prepMinutes: 15, colorValue: 0xFFB71C1C,
    options: const [
      CounterOption(id: 'size', labelEn: 'Cube size', labelAr: 'حجم المكعبات', choicesEn: ['Small', 'Medium', 'Large'], choicesAr: ['صغير', 'متوسط', 'كبير']),
      CounterOption(id: 'trim', labelEn: 'Fat', labelAr: 'الدهن', choicesEn: ['Lean, trimmed', 'Normal'], choicesAr: ['صافي', 'عادي']),
      _pack,
    ],
  ),
  CounterItem(
    id: 'c_escalope', counter: CounterType.butcher, nameEn: 'Veal escalope', nameAr: 'إسكالوب بتلو',
    pricePerKg: Money.fromPounds(520), minKg: 0.5, stepKg: 0.25, prepMinutes: 20, colorValue: 0xFFD84315,
    options: const [
      CounterOption(id: 'thick', labelEn: 'Thickness', labelAr: 'السُمك', choicesEn: ['Thin', 'Medium', 'Thick'], choicesAr: ['رفيع', 'متوسط', 'سميك']),
      CounterOption(id: 'bread', labelEn: 'Breaded', labelAr: 'بانيه', choicesEn: ['No', 'Yes, breaded'], choicesAr: ['لا', 'نعم، بانيه']),
    ],
  ),
  CounterItem(
    id: 'c_lamb', counter: CounterType.butcher, nameEn: 'Lamb chops', nameAr: 'ريش ضاني',
    pricePerKg: Money.fromPounds(650), minKg: 0.5, stepKg: 0.25, prepMinutes: 15, colorValue: 0xFF8E244D,
    options: const [
      CounterOption(id: 'cut', labelEn: 'Cut', labelAr: 'القطعية', choicesEn: ['Single rib', 'Double rib'], choicesAr: ['ريشة واحدة', 'ريشتين']),
      CounterOption(id: 'marinade', labelEn: 'Marinade', labelAr: 'التتبيلة', choicesEn: ['None', 'Grill marinade'], choicesAr: ['بدون', 'تتبيلة مشوي']),
    ],
  ),
  CounterItem(
    id: 'c_chicken', counter: CounterType.butcher, nameEn: 'Chicken breast fillet', nameAr: 'صدور فراخ فيليه',
    pricePerKg: Money.fromPounds(260), minKg: 0.5, stepKg: 0.25, prepMinutes: 10, colorValue: 0xFFFFAB91,
    options: const [
      CounterOption(id: 'cut', labelEn: 'Cut', labelAr: 'التقطيع', choicesEn: ['Whole fillet', 'Strips', 'Cubes', 'Shawarma slices'], choicesAr: ['فيليه كامل', 'شرائح', 'مكعبات', 'شاورما']),
      CounterOption(id: 'marinade', labelEn: 'Marinade', labelAr: 'التتبيلة', choicesEn: ['None', 'Shish tawook', 'Shawarma'], choicesAr: ['بدون', 'شيش طاووق', 'شاورما']),
    ],
  ),
  CounterItem(
    id: 'd_roumy', counter: CounterType.deli, nameEn: 'Roumy cheese', nameAr: 'جبنة رومي',
    pricePerKg: Money.fromPounds(420), minKg: 0.125, stepKg: 0.125, prepMinutes: 5, colorValue: 0xFFFFB74D,
    catalogProductId: 'roumy',
    options: const [
      CounterOption(id: 'age', labelEn: 'Age', labelAr: 'التعتيق', choicesEn: ['Fresh', 'Medium', 'Aged'], choicesAr: ['طازة', 'متوسط', 'قديمة']),
      _slice,
    ],
  ),
  CounterItem(
    id: 'd_turkey', counter: CounterType.deli, nameEn: 'Smoked turkey', nameAr: 'تركي مدخن',
    pricePerKg: Money.fromPounds(600), minKg: 0.125, stepKg: 0.125, prepMinutes: 5, colorValue: 0xFFF48FB1,
    options: const [_slice],
  ),
  CounterItem(
    id: 'd_pastrami', counter: CounterType.deli, nameEn: 'Beef pastrami', nameAr: 'بسطرمة',
    pricePerKg: Money.fromPounds(780), minKg: 0.125, stepKg: 0.125, prepMinutes: 5, colorValue: 0xFFAD1457,
    options: const [_slice],
  ),
  CounterItem(
    id: 'd_istanbouli', counter: CounterType.deli, nameEn: 'Istanbouli cheese', nameAr: 'جبنة إسطنبولي',
    pricePerKg: Money.fromPounds(160), minKg: 0.25, stepKg: 0.125, prepMinutes: 3, colorValue: 0xFFFFF59D,
    options: const [
      CounterOption(id: 'chili', labelEn: 'Chili', labelAr: 'الشطة', choicesEn: ['Mild', 'Hot'], choicesAr: ['عادي', 'حار']),
    ],
  ),
  CounterItem(
    id: 'd_olives', counter: CounterType.deli, nameEn: 'Green olives', nameAr: 'زيتون أخضر',
    pricePerKg: Money.fromPounds(120), minKg: 0.25, stepKg: 0.125, prepMinutes: 3, colorValue: 0xFF9CCC65,
    options: const [
      CounterOption(id: 'type', labelEn: 'Type', labelAr: 'النوع', choicesEn: ['Whole', 'Pitted', 'Stuffed'], choicesAr: ['بالبذر', 'منزوع البذر', 'محشي']),
    ],
  ),
];

final _byId = {for (final p in products) p.id: p};

PurchaseLine _line(String id, double qty) =>
    PurchaseLine(productId: id, quantity: qty, lineTotal: _byId[id]!.price * qty);

Purchase _purchase(String id, DateTime date, PurchaseSource source, List<PurchaseLine> lines,
        {String store = 'Hyper New Cairo'}) =>
    Purchase(
      id: id,
      storeName: store,
      date: date,
      source: source,
      lines: lines,
      total: lines.fold(Money.zero, (s, l) => s + l.lineTotal),
    );

/// Six months of history for [demoPhone]: a big trip after each payday
/// (around the 24th) and weekly top-ups for fresh food. Recorded at the till
/// against the customer's phone number, before they ever installed the app.
List<Purchase> demoHistory(DateTime now) {
  final out = <Purchase>[];
  for (var m = 6; m >= 1; m--) {
    final date = DateTime(now.year, now.month - m, 24, 19, 30);
    final monthly = <PurchaseLine>[
      _line('rice', 2),
      _line('oil', 1),
      _line('sugar', 2),
      _line('tea', 1),
      _line('pasta', 3),
      _line('tuna', 3),
      _line('beans', 2),
      _line('detergent', 1),
      _line('dish', 1),
      _line('tissues', 1),
      _line('diapers', 1),
      _line('wipes', 2),
      _line('water', 2),
      _line('cheese', 1),
      _line('eggs', 1),
      if (m.isEven) _line('nescafe', 1),
      if (m.isOdd) _line('butter', 1),
    ];
    out.add(_purchase('M$m', date, m == 3 ? PurchaseSource.receiptQr : PurchaseSource.posLinked, monthly));
  }
  for (var w = 8; w >= 1; w--) {
    final date = now.subtract(Duration(days: w * 7 - 1, hours: 3));
    out.add(_purchase(
      'W$w',
      date,
      w == 5 ? PurchaseSource.receiptPhoto : PurchaseSource.posLinked,
      [
        _line('milk', 4),
        _line('yogurt', 6),
        _line('toast', 1),
        _line('tomatoes', 1.5),
        _line('potatoes', 2),
        _line('bananas', 1),
        if (w.isEven) _line('cucumbers', 1),
        if (w % 3 == 0) _line('chipsy', 3),
        if (w % 2 == 1) _line('pepsi', 2),
        if (w % 4 == 0) _line('chicken', 1.4),
      ],
      store: 'Hyper New Cairo',
    ));
  }
  out.sort((a, b) => b.date.compareTo(a.date));
  return out;
}

/// Text a phone's OCR might return for a paper receipt; used by the
/// "Try a sample receipt" button.
const sampleReceiptText = '''
HYPER NEW CAIRO
Receipt 48877   Cashier 12
14/12/2026  18:42
JUHAYNA MLK 1L          2 x 42.00      84.00
6221007012345 RICE DOHA 1KG            45.00
TOMATO KG       1.500 x 18.00          27.00
CRYSTAL SUNFL OIL                     140.00
فول أمريكانا ٤٠٠ جم                     ٢٤٫٠٠
CHIPSY SALT 70G         3 x 15.00      45.00
SUBTOTAL                              365.00
VAT 0%                                  0.00
TOTAL                                 365.00
CASH                                  400.00
CHANGE                                 35.00
''';
