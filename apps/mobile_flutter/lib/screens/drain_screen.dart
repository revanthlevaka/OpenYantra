import 'package:flutter/material.dart';
import '../services/db_path.dart';
import '../services/ffi_bridge.dart';

class DrainScreen extends StatefulWidget {
  const DrainScreen({super.key});

  @override
  State<DrainScreen> createState() => _DrainScreenState();
}

class _DrainScreenState extends State<DrainScreen> {
  OyantraFfiBridge? _bridge;
  List<Map<String, String>> _pending = [
    {'sheet': 'Corrections', 'topic': 'SQLite WAL Mode', 'detail': 'Always enable WAL mode for concurrent reads'},
    {'sheet': 'Quarantine', 'topic': 'Local AI Default', 'detail': 'Default macOS Nidra to Apple Foundation Model (ANE)'},
  ];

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
      _loadPending();
    } catch (_) {
      _bridge = null;
    }
  }

  void _loadPending() {
    final bridge = _bridge;
    if (bridge == null) return;
    try {
      final corrections = bridge.listSheet('Corrections', limit: 25);
      final quarantine = bridge.listSheet('Quarantine', limit: 25);
      final loaded = <Map<String, String>>[
        for (final r in corrections)
          {
            'sheet': (r['sheet'] ?? 'Corrections').toString(),
            'topic': (r['topic'] ?? 'Untitled').toString(),
            'detail': (r['content'] ?? '').toString(),
          },
        for (final r in quarantine)
          {
            'sheet': (r['sheet'] ?? 'Quarantine').toString(),
            'topic': (r['topic'] ?? 'Untitled').toString(),
            'detail': (r['content'] ?? '').toString(),
          },
      ];
      if (loaded.isNotEmpty) {
        setState(() => _pending = loaded);
      }
    } catch (_) {
      // Keep fallback items if FFI query fails.
    }
  }

  @override
  void dispose() {
    _bridge?.close();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_pending.isEmpty) {
      return const Center(
        child: Text('Corrections & Quarantine queue is clear.', style: TextStyle(color: Color(0xFF1AA167))),
      );
    }
    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: _pending.length,
      itemBuilder: (ctx, i) {
        final item = _pending[i];
        return Dismissible(
          key: ValueKey('${item['sheet']}:${item['topic']}'),
          onDismissed: (dir) {
            final isApprove = dir == DismissDirection.startToEnd;
            final action = isApprove ? 'Approved' : 'Rejected';
            var tombstoned = 0;
            if (!isApprove && _bridge != null) {
              try {
                tombstoned = _bridge!.tombstone(
                  sheet: item['sheet'] ?? 'Corrections',
                  topic: item['topic']!,
                  author: 'mobile_flutter',
                );
              } catch (_) {
                tombstoned = 0;
              }
            }
            setState(() => _pending.removeAt(i));
            final suffix = tombstoned > 0 ? ' (tombstoned $tombstoned)' : '';
            ScaffoldMessenger.of(ctx).showSnackBar(
              SnackBar(content: Text('$action: ${item['topic']}$suffix')),
            );
          },
          background: Container(
            color: const Color(0xFF1AA167),
            alignment: Alignment.centerLeft,
            padding: const EdgeInsets.only(left: 20),
            child: const Text('APPROVE', style: TextStyle(fontWeight: FontWeight.bold)),
          ),
          secondaryBackground: Container(
            color: const Color(0xFFE84520),
            alignment: Alignment.centerRight,
            padding: const EdgeInsets.only(right: 20),
            child: const Text('REJECT', style: TextStyle(fontWeight: FontWeight.bold)),
          ),
          child: Card(
            color: const Color(0xFF161618),
            child: ListTile(
              title: Text(item['topic']!),
              subtitle: Text('${item['detail']}\nSwipe right to approve, left to reject'),
              isThreeLine: true,
            ),
          ),
        );
      },
    );
  }
}
