import 'package:flutter/material.dart';
import '../services/ai_provider_service.dart';
import '../services/db_path.dart';
import '../services/ffi_bridge.dart';

class BriefingScreen extends StatefulWidget {
  const BriefingScreen({super.key});

  @override
  State<BriefingScreen> createState() => _BriefingScreenState();
}

class _BriefingScreenState extends State<BriefingScreen> {
  OyantraFfiBridge? _bridge;
  List<Map<String, dynamic>> _loops = [];
  List<Map<String, dynamic>> _beliefs = [];
  String? _dreamSummary;
  bool _dreamRunning = false;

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
      _loadBriefing();
    } catch (_) {
      _bridge = null;
    }
  }

  void _loadBriefing() {
    final bridge = _bridge;
    if (bridge == null) return;
    try {
      final loops = bridge.listSheet('Open Loops', limit: 20);
      final beliefs = bridge.listSheet('Beliefs', limit: 20);
      setState(() {
        _loops = loops;
        _beliefs = beliefs;
      });
    } catch (_) {
      // Keep existing state if FFI query fails.
    }
  }

  void _triggerDream() {
    if (_dreamRunning) return;
    setState(() => _dreamRunning = true);
    String? summary;
    String message = 'Nidra consolidation unavailable offline';
    try {
      if (_bridge != null) {
        final report = _bridge!.dream();
        summary = report['summary']?.toString();
        final reviewed = report['open_loops_reviewed'] ?? 0;
        final provider = report['provider'] ?? 'local';
        message = 'Nidra complete ($provider): $reviewed open loops reviewed';
        _loadBriefing();
      }
    } catch (e) {
      message = 'Nidra consolidation failed: $e';
    }
    if (!mounted) return;
    setState(() {
      _dreamRunning = false;
      if (summary != null && summary.isNotEmpty) {
        _dreamSummary = summary;
      }
    });
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message)),
    );
  }

  @override
  void dispose() {
    _bridge?.close();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final ai = MobileAiProvider.detectDefault();
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          color: const Color(0xFF161618),
          child: Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const ListTile(
                  title: Text('Morning Briefing', style: TextStyle(color: Color(0xFFF5A000), fontWeight: FontWeight.bold)),
                  subtitle: Text('Urgent Open Loops, overdue tasks, and Nidra-Vichara drift alerts synced E2EE from your desktop vault.'),
                ),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 16),
                  child: ElevatedButton.icon(
                    onPressed: _dreamRunning ? null : _triggerDream,
                    icon: const Icon(Icons.nights_stay, size: 18),
                    label: Text(_dreamRunning ? 'Running Nidra...' : 'Run Nidra Consolidation'),
                  ),
                ),
              ],
            ),
          ),
        ),
        if (_dreamSummary != null) ...[
          const SizedBox(height: 8),
          Card(
            color: const Color(0xFF161618),
            child: ListTile(
              title: const Text('Nidra Dream Report', style: TextStyle(color: Color(0xFF1AA167), fontWeight: FontWeight.bold)),
              subtitle: Text(_dreamSummary!),
            ),
          ),
        ],
        const SizedBox(height: 8),
        if (_loops.isEmpty && _beliefs.isEmpty)
          const Card(
            color: Color(0xFF161618),
            child: ListTile(
              title: Text('Open Loop: E2EE Cloud Sync Rollout'),
              subtitle: Text('Priority: High  |  TTL: 3 days remaining'),
            ),
          ),
        for (final loop in _loops) ...[
          Card(
            color: const Color(0xFF161618),
            child: ListTile(
              title: Text('Open Loop: ${loop['topic'] ?? 'Untitled'}'),
              subtitle: Text(
                '${loop['content'] ?? ''}\nImportance: ${loop['importance'] ?? 5}  |  ${loop['lifecycle'] ?? 'active'}',
              ),
              isThreeLine: true,
            ),
          ),
          const SizedBox(height: 8),
        ],
        for (final belief in _beliefs) ...[
          Card(
            color: const Color(0xFF161618),
            child: ListTile(
              title: Text('Belief: ${belief['topic'] ?? 'Untitled'}'),
              subtitle: Text(
                '${belief['content'] ?? ''}\nImportance: ${belief['importance'] ?? 5}  |  ${belief['lifecycle'] ?? 'active'}',
              ),
              isThreeLine: true,
            ),
          ),
          const SizedBox(height: 8),
        ],
        Card(
          color: const Color(0xFF161618),
          child: ListTile(
            title: Text('Local AI: ${ai.label}'),
            subtitle: const Text('Zero-cloud on-device inference (0 MB extra RAM)'),
          ),
        ),
      ],
    );
  }
}
