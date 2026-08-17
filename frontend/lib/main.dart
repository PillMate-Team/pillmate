import 'package:flutter/material.dart';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';
import 'package:pillmate_flutter/core/notifications/notification_service.dart';
import 'package:pillmate_flutter/features/home/presentation/pages/dashboard_page.dart';
import 'package:pillmate_flutter/features/schedule/presentation/pages/schedule_page.dart';
import 'package:pillmate_flutter/features/auth/presentation/pages/login_page.dart';
import 'package:pillmate_flutter/features/profile/presentation/pages/profile_page.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await NotificationService.initialize();
  runApp(const PillMateApp());
}

class PillMateApp extends StatelessWidget {
  const PillMateApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'PillMate Pro',
      theme: AppTheme.lightTheme,
      debugShowCheckedModeBanner: false,
      home: const LoginPage(),
    );
  }
}

class MainScreen extends StatefulWidget {
  final int userId;
  final String userName;

  const MainScreen({
    super.key,
    required this.userId,
    required this.userName,
  });

  @override
  State<MainScreen> createState() => _MainScreenState();
}

class _MainScreenState extends State<MainScreen> {
  int _selectedIndex = 1;

  @override
  Widget build(BuildContext context) {
    final List<Widget> pages = [
      SchedulePage(userId: widget.userId),
      DashboardPage(
        userId: widget.userId,
        userName: widget.userName,
      ), // 챗봇이 포함된 대시보드
      MyProfilePage(
        userId: widget.userId,
        userName: widget.userName,
      ),
    ];

    return Scaffold(
      // 💡 [수정] Stack을 제거하여 챗봇이 모든 화면을 덮지 않게 함
      body: pages[_selectedIndex],
      bottomNavigationBar: Container(
        decoration: BoxDecoration(
          boxShadow: [
            BoxShadow(
              color: Colors.black.withOpacity(0.04),
              blurRadius: 20,
              offset: const Offset(0, -4),
            ),
          ],
        ),
        child: BottomNavigationBar(
          currentIndex: _selectedIndex,
          onTap: (index) {
            setState(() {
              _selectedIndex = index;
            });
          },
          type: BottomNavigationBarType.fixed,
          backgroundColor: Colors.white,
          selectedItemColor: AppTheme.primaryBlue,
          unselectedItemColor: Colors.grey[400],
          selectedFontSize: 12,
          unselectedFontSize: 12,
          items: const [
            BottomNavigationBarItem(
                icon: Icon(LucideIcons.clock), label: "복약알림"),
            BottomNavigationBarItem(icon: Icon(LucideIcons.home), label: "홈"),
            BottomNavigationBarItem(
                icon: Icon(LucideIcons.user), label: "내 정보"),
          ],
        ),
      ),
    );
  }
}
