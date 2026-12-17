class Customer {
  const Customer({
    required this.id,
    required this.phone,
    required this.name,
    required this.deviceSecret,
  });

  final String id;

  /// The key everything is saved under: purchases made at the till with this
  /// number are already waiting when the customer first opens the app.
  final String phone;
  final String name;

  /// Issued at sign-in, kept on the device, used to generate the member QR
  /// offline. Never shown to the user.
  final String deviceSecret;
}
