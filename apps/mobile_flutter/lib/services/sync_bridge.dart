import 'dart:convert';
import 'package:http/http.dart' as http;

/// FFI / HTTP Sync Bridge connecting Flutter UI to `oyantra-sync-core` (via
/// `flutter_rust_bridge` in production builds) and the Zero-Knowledge Cloud Relay.
class OyantraSyncBridge {
  final String relayUrl;
  final String vaultId;

  OyantraSyncBridge({
    this.relayUrl = 'http://127.0.0.1:7333',
    this.vaultId = 'default',
  });

  Future<bool> checkRelayHealth() async {
    try {
      final res = await http.get(Uri.parse('$relayUrl/health'));
      return res.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  Future<List<dynamic>> pullEncryptedDeltas({int sinceSeq = 0}) async {
    final res = await http.get(
      Uri.parse('$relayUrl/v1/vaults/$vaultId/deltas?since=$sinceSeq'),
    );
    if (res.statusCode != 200) return [];
    final data = jsonDecode(res.body) as Map<String, dynamic>;
    return (data['deltas'] as List<dynamic>?) ?? [];
  }
}
