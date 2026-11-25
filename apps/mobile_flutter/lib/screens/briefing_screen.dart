import 'package:flutter/material.dart';

class BriefingScreen extends StatelessWidget {
  const BriefingScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: const [
        Card(
          color: Color(0xFF161618),
          child: ListTile(
            title: Text('Morning Briefing', style: TextStyle(color: Color(0xFFF5A000), fontWeight: FontWeight.bold)),
            subtitle: Text('Urgent Open Loops, overdue tasks, and Nidra-Vichara drift alerts synced E2EE from your desktop vault.'),
          ),
        ),
        SizedBox(height: 8),
        Card(
          color: Color(0xFF161618),
          child: ListTile(
            title: Text('Open Loop: E2EE Cloud Sync Rollout'),
            subtitle: Text('Priority: High  |  TTL: 3 days remaining'),
          ),
        ),
      ],
    );
  }
}
