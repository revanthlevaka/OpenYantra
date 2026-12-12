import 'package:flutter/material.dart';

class AuthSyncScreen extends StatefulWidget {
  const AuthSyncScreen({super.key});

  @override
  State<AuthSyncScreen> createState() => _AuthSyncScreenState();
}

class _AuthSyncScreenState extends State<AuthSyncScreen> {
  final _emailCtrl = TextEditingController();
  final _passCtrl = TextEditingController();
  bool _accountSignedIn = false;
  bool _vaultUnlocked = false;

  @override
  void dispose() {
    _emailCtrl.dispose();
    _passCtrl.dispose();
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
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text('1. Cloud Account (Subscription)', style: TextStyle(fontWeight: FontWeight.bold)),
                const SizedBox(height: 8),
                TextField(
                  controller: _emailCtrl,
                  decoration: const InputDecoration(hintText: 'Email for magic link / Passkey', border: OutlineInputBorder()),
                ),
                const SizedBox(height: 10),
                ElevatedButton(
                  onPressed: () => setState(() => _accountSignedIn = true),
                  child: Text(_accountSignedIn ? 'Signed In (Cloud Active)' : 'Sign In / Passkey / Apple ID'),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
        Card(
          color: const Color(0xFF161618),
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text('2. Zero-Knowledge Vault Unlock', style: TextStyle(fontWeight: FontWeight.bold)),
                const SizedBox(height: 6),
                const Text('Key stays on-device in Keychain / Keystore.', style: TextStyle(fontSize: 11, color: Colors.grey)),
                const SizedBox(height: 10),
                OutlinedButton.icon(
                  onPressed: () => setState(() => _vaultUnlocked = true),
                  icon: const Icon(Icons.qr_code_scanner),
                  label: const Text('Pair via Desktop QR (X25519)'),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: _passCtrl,
                  obscureText: true,
                  decoration: const InputDecoration(hintText: 'Or enter Vault Passphrase (Argon2id)', border: OutlineInputBorder()),
                ),
                const SizedBox(height: 10),
                ElevatedButton(
                  onPressed: () => setState(() => _vaultUnlocked = true),
                  child: Text(_vaultUnlocked ? 'Vault Unlocked (E2EE Syncing)' : 'Unlock Vault Locally'),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}
