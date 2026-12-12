import 'dart:io' show Platform;

class MobileAiProvider {
  final String id;
  final String label;
  final bool offline;

  const MobileAiProvider({
    required this.id,
    required this.label,
    required this.offline,
  });

  /// Defaults to Apple Foundation Model (ANE) on iOS when available,
  /// and deterministic/local fallback on Android.
  static MobileAiProvider detectDefault({bool afmSupportedOnDevice = true}) {
    if (Platform.isIOS && afmSupportedOnDevice) {
      return const MobileAiProvider(
        id: 'apple-fm',
        label: 'Apple Foundation Model (iOS ANE)',
        offline: true,
      );
    }
    return const MobileAiProvider(
      id: 'heuristic',
      label: 'On-Device Heuristic Engine',
      offline: true,
    );
  }
}
