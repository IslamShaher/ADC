/// Money is stored as whole piasters (1 EGP = 100 piasters) so that sums
/// never suffer from floating point rounding.
class Money implements Comparable<Money> {
  const Money(this.piasters);

  factory Money.fromPounds(num pounds) => Money((pounds * 100).round());

  static const zero = Money(0);

  final int piasters;

  double get pounds => piasters / 100;

  Money operator +(Money other) => Money(piasters + other.piasters);
  Money operator -(Money other) => Money(piasters - other.piasters);
  Money operator *(num factor) => Money((piasters * factor).round());

  bool operator >(Money other) => piasters > other.piasters;
  bool operator <(Money other) => piasters < other.piasters;

  @override
  int compareTo(Money other) => piasters.compareTo(other.piasters);

  @override
  bool operator ==(Object other) => other is Money && other.piasters == piasters;

  @override
  int get hashCode => piasters.hashCode;

  /// "EGP 1,234.50" in English, "1,234.50 ج.م" in Arabic.
  String format({bool arabic = false}) {
    final negative = piasters < 0;
    final abs = piasters.abs();
    final whole = abs ~/ 100;
    final frac = (abs % 100).toString().padLeft(2, '0');
    final grouped = _group(whole);
    final number = '${negative ? '-' : ''}$grouped.$frac';
    return arabic ? '$number ج.م' : 'EGP $number';
  }

  static String _group(int value) {
    final s = value.toString();
    final buf = StringBuffer();
    for (var i = 0; i < s.length; i++) {
      if (i > 0 && (s.length - i) % 3 == 0) buf.write(',');
      buf.write(s[i]);
    }
    return buf.toString();
  }

  @override
  String toString() => format();
}
