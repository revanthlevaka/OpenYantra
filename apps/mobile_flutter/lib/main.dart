import 'package:flutter/material.dart';
import 'screens/auth_screen.dart';
import 'screens/briefing_screen.dart';
import 'screens/capture_screen.dart';
import 'screens/drain_screen.dart';
import 'screens/settings_screen.dart';

void main() => runApp(const OyantraMobileApp());

class OyantraMobileApp extends StatelessWidget {
  const OyantraMobileApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'OpenYantra',
      debugShowCheckedModeBanner: false,
      themeMode: ThemeMode.dark,
      darkTheme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF0A0A0B),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF1C6FFF),
          secondary: Color(0xFFF5A000),
          surface: Color(0xFF111113),
        ),
        fontFamily: 'monospace',
      ),
      home: const OyantraHome(),
    );
  }
}

class OyantraHome extends StatefulWidget {
  const OyantraHome({super.key});

  @override
  State<OyantraHome> createState() => _OyantraHomeState();
}

class _OyantraHomeState extends State<OyantraHome> {
  int _idx = 0;
  final _screens = const [
    CaptureScreen(),
    BriefingScreen(),
    DrainScreen(),
    AuthSyncScreen(),
    SettingsScreen(),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        backgroundColor: const Color(0xFF111113),
        title: const Text('OpenYantra  v1.0.0', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
        actions: const [
          Padding(
            padding: EdgeInsets.only(right: 16),
            child: Center(
              child: Text('E2EE', style: TextStyle(color: Color(0xFF1AA167), fontSize: 11, fontWeight: FontWeight.bold)),
            ),
          )
        ],
      ),
      body: _screens[_idx],
      bottomNavigationBar: NavigationBar(
        backgroundColor: const Color(0xFF111113),
        selectedIndex: _idx,
        onDestinationSelected: (i) => setState(() => _idx = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.add_circle_outline), label: 'Capture'),
          NavigationDestination(icon: Icon(Icons.wb_sunny_outlined), label: 'Briefing'),
          NavigationDestination(icon: Icon(Icons.swipe_outlined), label: 'Drain'),
          NavigationDestination(icon: Icon(Icons.cloud_sync_outlined), label: 'Sync'),
          NavigationDestination(icon: Icon(Icons.settings_outlined), label: 'Settings'),
        ],
      ),
    );
  }
}
