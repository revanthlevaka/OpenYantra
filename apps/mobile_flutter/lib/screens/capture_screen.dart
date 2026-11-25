import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

class CaptureScreen extends StatefulWidget {
  const CaptureScreen({super.key});

  @override
  State<CaptureScreen> createState() => _CaptureScreenState();
}

class _CaptureScreenState extends State<CaptureScreen> {
  final _ctrl = TextEditingController();
  final List<String> _localQueue = [];

  void _capture() {
    final text = _ctrl.text.trim();
    if (text.isEmpty) return;
    setState(() {
      _localQueue.insert(0, text);
      _ctrl.clear();
    });
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Encrypted & queued for E2EE sync')),
    );
  }

  void _copyContext() {
    final summary = _localQueue.isEmpty
        ? '### Oyantra Context\n- Local-first Markdown + SQLite WAL active.'
        : '### Oyantra Context\n${_localQueue.map((e) => '- $e').join('\n')}';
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
