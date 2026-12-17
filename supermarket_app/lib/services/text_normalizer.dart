/// Helpers for comparing product names written in English or Arabic, as they
/// appear on shelves, in the catalog and on short printed receipts.
class TextNormalizer {
  static const _arabicIndic = '٠١٢٣٤٥٦٧٨٩';
  static const _easternArabicIndic = '۰۱۲۳۴۵۶۷۸۹';

  /// Converts Arabic-Indic digits and the Arabic decimal separator to ASCII.
  static String westernDigits(String input) {
    final buf = StringBuffer();
    for (final rune in input.runes) {
      final ch = String.fromCharCode(rune);
      var i = _arabicIndic.indexOf(ch);
      if (i < 0) i = _easternArabicIndic.indexOf(ch);
      if (i >= 0) {
        buf.write(i);
      } else if (ch == '٫') {
        buf.write('.');
      } else if (ch == '٬') {
        buf.write(',');
      } else {
        buf.write(ch);
      }
    }
    return buf.toString();
  }

  /// Lower-cases, unifies Arabic letter forms, drops diacritics and
  /// punctuation, and collapses whitespace.
  static String normalize(String input) {
    var s = westernDigits(input).toLowerCase();
    s = s
        .replaceAll(RegExp('[أإآٱ]'), 'ا')
        .replaceAll('ة', 'ه')
        .replaceAll('ى', 'ي')
        .replaceAll('ؤ', 'و')
        .replaceAll('ئ', 'ي')
        .replaceAll(RegExp('[\u064B-\u0652\u0640]'), ''); // tashkeel, tatweel
    s = s.replaceAll(RegExp(r'[^a-z0-9\u0621-\u064A\s]'), ' ');
    return s.replaceAll(RegExp(r'\s+'), ' ').trim();
  }

  static List<String> tokens(String input) =>
      normalize(input).split(' ').where((t) => t.isNotEmpty).toList();

  /// True when receipt token [a] plausibly abbreviates catalog token [b] or
  /// the reverse: "mlk" ~ "milk", "juhayna" ~ "juhay", "1l" ~ "1l".
  static bool tokensMatch(String a, String b) {
    if (a == b) return true;
    final short = a.length <= b.length ? a : b;
    final long = a.length <= b.length ? b : a;
    if (short.length < 2) return false;
    if (long.startsWith(short) && short.length >= 3) return true;
    // Abbreviation: same first letter and all letters of the short token
    // appear in order inside the long one ("chkn" in "chicken").
    if (short[0] != long[0] || short.length < 3) return false;
    var j = 0;
    for (var i = 0; i < long.length && j < short.length; i++) {
      if (long[i] == short[j]) j++;
    }
    return j == short.length;
  }
}
