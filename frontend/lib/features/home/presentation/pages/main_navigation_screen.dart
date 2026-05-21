import 'package:flutter/material.dart';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';
import 'package:pillmate_flutter/features/home/presentation/pages/dashboard_page.dart';
// 💡 패키지명을 이용한 절대 경로로 정확하게 ProfilePage를 가져옵니다.
import 'package:pillmate_flutter/features/profile/presentation/pages/profile_page.dart';

class MainNavigationScreen extends StatefulWidget {
  const MainNavigationScreen({super.key});

  @override
  State<MainNavigationScreen> createState() => _MainNavigationScreenState();
}

class _MainNavigationScreenState extends State<MainNavigationScreen> {
  int _selectedIndex = 1; // 시작할 때 '홈(Index 1)'이 기본 선택

  // 탭바와 연결될 하위 화면 리스트
  final List<Widget> _screens = [
    const Scaffold(body: Center(child: Text("복약알림 화면 (준비중)"))),
    const DashboardPage(),
    const MyProfilePage(), // 💡 성찬님이 작성하신 그 ProfilePage가 여기에 바인딩됩니다.
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: IndexedStack(
        key: ValueKey(_selectedIndex), // 💡 탭이 바뀔 때 화면을 강제로 다시 그리도록 key 추가
        index: _selectedIndex,
        children: _screens,
      ),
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
            print("▶️ 클릭된 탭 인덱스: $index"); // 디버깅용 로그 추가
            setState(() {
              _selectedIndex = index;
            });
          },
          backgroundColor: Colors.white,
          selectedItemColor: AppTheme.primaryBlue,
          unselectedItemColor: Colors.grey[400],
          selectedFontSize: 12,
          unselectedFontSize: 12,
          type: BottomNavigationBarType.fixed,
          items: const [
            BottomNavigationBarItem(
              icon: Icon(LucideIcons.clock),
              label: '복약알림',
            ),
            BottomNavigationBarItem(
              icon: Icon(LucideIcons.home),
              label: '홈',
            ),
            BottomNavigationBarItem(
              icon: Icon(LucideIcons.user),
              label: '내 정보',
            ),
          ],
        ),
      ),
    );
  }
}
