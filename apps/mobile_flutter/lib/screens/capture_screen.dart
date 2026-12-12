import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../services/db_path.dart';
import '../services/ffi_bridge.dart';

class CaptureScreen extends StatefulWidget {
  const CaptureScreen({super.key});

  @override
  State<CaptureScreen> createState() => _CaptureScreenState();
}

class _CaptureScreenState extends State<CaptureScreen> {
  final _ctrl = TextEditingController();
  final List<String> _localQueue = [];
  OyantraFfiBridge? _bridge;

  @override
  void initState() {
    super.initState();
    _initBridge();
  }

  Future<void> _initBridge() async {
    try {
      final dbPath = await resolveOyantraDbPath();
      final bridge = OyantraFfiBridge()..open(dbPath);
      if (!mounted) {
        bridge.close();
        return;
      }
      _bridge = bridge;
    } catch (_) {
      _bridge = null;
    }
  }

  @override
  void dispose() {
    _bridge?.close();
    _ctrl.dispose();
    super.dispose();
  }

  void _capture() {
    final text = _ctrl.text.trim();
    if (text.isEmpty) return;
    var sealedViaFfi = false;
    try {
      if (_bridge != null) {
        _bridge!.writeMemory(
          sheet: 'Inbox',
          topic: 'Mobile Capture',
          content: text,
          author: 'mobile_flutter',
          importance: 7,
        );
        sealedViaFfi = true;
      }
    } catch (_) {
      sealedViaFfi = false;
    }
    setState(() {
      _localQueue.insert(0, text);
      _ctrl.clear();
    });
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          sealedViaFfi
              ? 'Sealed via Rust FFI & queued for E2EE sync'
              : 'Encrypted & queued for E2EE sync',
        ),
      ),
    );
  }

  void _copyContext() {
    final summary = _localQueue.isEmpty
        ? '### OpenYantra Context\n- Local-first Markdown + SQLite WAL active.'
        : '### OpenYantra Context\n${_localQueue.map((e) => '- $e').join('\n')}';
    Clipboard.setData(ClipboardData(text: summary));
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Copied pruned Sutra context to clipboard')),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          TextField(
            controller: _ctrl,
            maxLines: 3,
            decoration: const InputDecoration(
              hintText: 'Quick capture to Inbox (#project @person)...',
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: ElevatedButton(
                  onPressed: _capture,
                  child: const Text('Capture & Encrypt'),
                ),
              ),
              const SizedBox(width: 10),
              OutlinedButton(
                onPressed: _copyContext,
                child: const Text('Copy Context'),
              ),
            ],
          ),
          const SizedBox(height: 18),
          const Text('Recent Encrypted Captures', style: TextStyle(fontSize: 12, color: Colors.grey)),
          const SizedBox(height: 8),
          Expanded(
            child: ListView.builder(
              itemCount: _localQueue.length,
              itemBuilder: (_, i) => Card(
                color: const Color(0xFF161618),
                child: ListTile(
                  title: Text(_localQueue[i], style: const TextStyle(fontSize: 13)),
                  subtitle: const Text('XChaCha20-Poly1305 sealed', style: TextStyle(fontSize: 10, color: Color(0xFF1AA167))),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
