import 'package:flutter/material.dart';

class DrainScreen extends StatefulWidget {
  const DrainScreen({super.key});

  @override
  State<DrainScreen> createState() => _DrainScreenState();
}

class _DrainScreenState extends State<DrainScreen> {
  final List<Map<String, String>> _pending = [
    {'topic': 'SQLite WAL Mode', 'detail': 'Always enable WAL mode for concurrent reads'},
    {'topic': 'Local AI Default', 'detail': 'Default macOS Nidra to Apple Foundation Model (ANE)'},
  ];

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
          key: ValueKey(item['topic']!),
          onDismissed: (dir) {
            final action = dir == DismissDirection.startToEnd ? 'Approved' : 'Rejected';
            setState(() => _pending.removeAt(i));
            ScaffoldMessenger.of(ctx).showSnackBar(
              SnackBar(content: Text('$action: ${item['topic']}')),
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
