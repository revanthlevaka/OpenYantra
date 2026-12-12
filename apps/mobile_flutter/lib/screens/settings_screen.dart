import 'package:flutter/material.dart';
import '../services/ai_provider_service.dart';
import '../services/db_path.dart';
import '../services/ffi_bridge.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late String _selectedProvider;
  OyantraFfiBridge? _bridge;
  bool _wifiOnlySync = false;
  bool _biometricLock = true;
  String _defaultFolder = 'Inbox';
  TimeOfDay _briefingTime = const TimeOfDay(hour: 8, minute: 0);
  final _relayCtrl = TextEditingController(text: 'http://127.0.0.1:7333');

  @override
  void initState() {
    super.initState();
    _selectedProvider = MobileAiProvider.detectDefault().id;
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
      final status = bridge.detectAi();
      final detected = status['provider']?.toString();
      if (detected != null && detected.isNotEmpty && mounted) {
        setState(() => _selectedProvider = detected);
      }
    } catch (_) {
      _bridge = null;
    }
  }

  Future<void> _pickBriefingTime() async {
    final picked = await showTimePicker(
      context: context,
      initialTime: _briefingTime,
    );
    if (picked != null && mounted) {
      setState(() => _briefingTime = picked);
    }
  }

  @override
  void dispose() {
    _bridge?.close();
    _relayCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          color: const Color(0xFF161618),
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Local AI Model', style: TextStyle(fontWeight: FontWeight.bold, color: Color(0xFFF5A000))),
                const SizedBox(height: 8),
                RadioListTile<String>(
                  value: 'apple-fm',
                  groupValue: _selectedProvider,
                  onChanged: (v) => setState(() => _selectedProvider = v!),
                  title: const Text('Apple Foundation Model (iOS ANE)', style: TextStyle(fontSize: 13)),
                  subtitle: const Text('Default on iOS · 0 MB extra RAM', style: TextStyle(fontSize: 11)),
                ),
                RadioListTile<String>(
                  value: 'heuristic',
                  groupValue: _selectedProvider,
                  onChanged: (v) => setState(() => _selectedProvider = v!),
                  title: const Text('On-Device Heuristic Engine', style: TextStyle(fontSize: 13)),
                  subtitle: const Text('Zero-dependency offline fallback', style: TextStyle(fontSize: 11)),
                ),
                RadioListTile<String>(
                  value: 'ollama',
                  groupValue: _selectedProvider,
                  onChanged: (v) => setState(() => _selectedProvider = v!),
                  title: const Text('Private LAN Ollama / Gateway', style: TextStyle(fontSize: 13)),
                  subtitle: const Text('Connect to home/office host', style: TextStyle(fontSize: 11)),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
        Card(
          color: const Color(0xFF161618),
          child: Column(
            children: [
              SwitchListTile(
                value: _biometricLock,
                onChanged: (v) => setState(() => _biometricLock = v),
                title: const Text('Biometric Vault Lock', style: TextStyle(fontSize: 13)),
                subtitle: const Text('Require Face ID / Fingerprint', style: TextStyle(fontSize: 11)),
              ),
              SwitchListTile(
                value: _wifiOnlySync,
                onChanged: (v) => setState(() => _wifiOnlySync = v),
                title: const Text('Wi-Fi Only E2EE Sync', style: TextStyle(fontSize: 13)),
              ),
              ListTile(
                title: const Text('Default Capture Folder', style: TextStyle(fontSize: 13)),
                trailing: DropdownButton<String>(
                  value: _defaultFolder,
                  items: const ['Inbox', 'Daily', 'Tasks']
                      .map((f) => DropdownMenuItem(value: f, child: Text(f)))
                      .toList(),
                  onChanged: (v) => setState(() => _defaultFolder = v!),
                ),
              ),
              ListTile(
                title: const Text('Morning Briefing Time', style: TextStyle(fontSize: 13)),
                subtitle: const Text('Defaults to 8:00 AM · Tap to match availability', style: TextStyle(fontSize: 11)),
                trailing: OutlinedButton(
                  onPressed: _pickBriefingTime,
                  child: Text(_briefingTime.format(context)),
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 4, 16, 14),
                child: TextField(
                  controller: _relayCtrl,
                  decoration: const InputDecoration(labelText: 'Cloud Relay URL', border: OutlineInputBorder()),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
