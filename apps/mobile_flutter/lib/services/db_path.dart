import 'dart:io' show Platform;
import 'package:path_provider/path_provider.dart';

/// Resolves an app-writable path for the Oyantra SQLite WAL database,
/// falling back to `'oyantra_mobile.db'` if platform directory lookup fails.
Future<String> resolveOyantraDbPath() async {
  try {
    final dir = await getApplicationDocumentsDirectory();
    final sep = Platform.pathSeparator;
    return '${dir.path}${sep}oyantra_mobile.db';
  } catch (_) {
    return 'oyantra_mobile.db';
  }
}
