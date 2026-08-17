import 'package:flutter/material.dart';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';
import 'package:pillmate_flutter/features/search/presentation/pages/search_page.dart';
import 'package:pillmate_flutter/features/report/presentation/pages/health_report_page.dart';
import 'package:pillmate_flutter/features/chatbot/presentation/widgets/chatbot_overlay.dart';
import 'package:pillmate_flutter/core/notifications/notification_service.dart';
import 'package:pillmate_flutter/features/home/presentation/pages/my_meds_page.dart';
import 'package:pillmate_flutter/features/camera/presentation/pages/camera_screen.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';

class DashboardPage extends StatefulWidget {
  final int userId;
  final String? userName;
  const DashboardPage({super.key, required this.userId, this.userName});

  @override
  State<DashboardPage> createState() => _DashboardPageState();
}

class _DashboardPageState extends State<DashboardPage> {
  bool isLoggedIn = true;
  String displayName = "사용자";
  bool _isLoading = true;
  List<Map<String, dynamic>> registeredMeds = [];

  @override
  void initState() {
    super.initState();
    _fetchBackendUserData();
    _fetchUserMedications();
    _syncNotifications();
  }

  Future<void> _syncNotifications() async {
    try {
      await NotificationService.requestPermissions();
      final url = Uri.parse(
          'http://192.168.55.70:8000/users/${widget.userId}/medication-schedules?enabled=true');
      final response = await http.get(url);
      if (response.statusCode == 200) {
        final List<dynamic> raw = jsonDecode(utf8.decode(response.bodyBytes));
        await NotificationService.rescheduleAll(
            raw.cast<Map<String, dynamic>>());
      }
    } catch (e) {
      debugPrint('알림 동기화 실패: $e');
    }
  }

  // 👤 백엔드 유저 데이터 가져오기
  Future<void> _fetchBackendUserData() async {
    try {
      final url = Uri.parse('http://192.168.55.70:8000/users/${widget.userId}');
      final response = await http.get(url);
      if (response.statusCode == 200) {
        final Map<String, dynamic> userData =
            jsonDecode(utf8.decode(response.bodyBytes));
        setState(() {
          if (userData['name'] != null) displayName = userData['name'];
        });
      }
    } catch (e) {
      print(e);
    }
  }

  // 💊 백엔드 약 목록 가져오기
  Future<void> _fetchUserMedications() async {
    try {
      final url =
          Uri.parse('http://192.168.55.70:8000/users/${widget.userId}/medications');
      final response = await http.get(url);
      if (response.statusCode == 200) {
        final List<dynamic> fetchedList =
            jsonDecode(utf8.decode(response.bodyBytes));
        setState(() {
          registeredMeds = fetchedList.map((med) {
            final medicationData = med['medication'] as Map<String, dynamic>?;
            return {
              "id": med['id'],
              "name": medicationData?['drug_name'] ?? "이름 없는 약",
              "time": med['frequency'] ?? "매일",
              "isChecked": false, // 초기값
            };
          }).toList();
          _isLoading = false;
        });
      }
    } catch (e) {
      setState(() => _isLoading = false);
    }
  }

  // 💡 [핵심] 복약 달성률 계산 함수
  double get adherenceRate {
    if (registeredMeds.isEmpty) return 0.0;
    int checkedCount =
        registeredMeds.where((m) => m['isChecked'] == true).length;
    return checkedCount / registeredMeds.length;
  }

  @override
  Widget build(BuildContext context) {
    if (_isLoading && displayName == "사용자") {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }

    return Scaffold(
      backgroundColor: AppTheme.backgroundSlate,
      appBar: AppBar(
        automaticallyImplyLeading: false,
        title: const Text("PillMate DUR",
            style: TextStyle(
                fontWeight: FontWeight.bold, color: AppTheme.primaryBlue)),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 16.0),
            child: Center(
                child: Text("$displayName 님",
                    style: const TextStyle(
                        color: Colors.black87, fontWeight: FontWeight.bold))),
          ),
          IconButton(
              icon: const Icon(LucideIcons.refreshCw, size: 20),
              onPressed: _fetchUserMedications),
          const SizedBox(width: 8),
        ],
        backgroundColor: AppTheme.backgroundSlate,
        elevation: 0,
      ),
      body: Stack(
        children: [
          SingleChildScrollView(
            physics: const BouncingScrollPhysics(),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 20.0),
              child: Column(
                children: [
                  const SizedBox(height: 10),
                  // 1. [변경] 달성률 배너
                  _buildAdherenceBanner(),
                  const SizedBox(height: 24),
                  // 2. [변경] 메뉴 그리드
                  _buildMenuGrid(),
                  const SizedBox(height: 32),
                  // 3. 체크리스트
                  if (registeredMeds.isNotEmpty) _buildChecklistSection(),
                  const SizedBox(height: 30),
                ],
              ),
            ),
          ),
          if (!_isLoading)
            Positioned.fill(
              child: ChatBotOverlay(
                userId: widget.userId,
                myMeds: registeredMeds,
                userName: displayName,
              ),
            ),
        ],
      ),
    );
  }

  // 📊 1. 복약 달성률 배너 (첫 번째 이미지 스타일)
  Widget _buildAdherenceBanner() {
    int total = registeredMeds.length;
    int checked = registeredMeds.where((m) => m['isChecked'] == true).length;
    int percent = (adherenceRate * 100).toInt();

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(30),
        boxShadow: [
          BoxShadow(
              color: Colors.black.withOpacity(0.03),
              blurRadius: 20,
              offset: const Offset(0, 10))
        ],
      ),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text("오늘의 복약 달성률",
                    style: TextStyle(
                        fontSize: 14,
                        color: Colors.grey,
                        fontWeight: FontWeight.w600)),
                const SizedBox(height: 4),
                Text("$percent% 달성",
                    style: const TextStyle(
                        fontSize: 24,
                        fontWeight: FontWeight.bold,
                        color: AppTheme.primaryBlue)),
                const SizedBox(height: 8),
                Text(
                  percent == 100
                      ? "완벽합니다! 모든 약을 복용하셨어요."
                      : "잘하고 계시네요! ${total - checked}알만 더 복용하면 완료입니다.",
                  style: TextStyle(
                      fontSize: 13, color: Colors.grey[600], height: 1.4),
                ),
              ],
            ),
          ),
          // 원형 차트 부분
          Stack(
            alignment: Alignment.center,
            children: [
              SizedBox(
                width: 70,
                height: 70,
                child: CircularProgressIndicator(
                  value: adherenceRate,
                  strokeWidth: 8,
                  backgroundColor: Colors.blue[50],
                  valueColor:
                      const AlwaysStoppedAnimation<Color>(AppTheme.primaryBlue),
                ),
              ),
              const Icon(LucideIcons.pill,
                  color: AppTheme.primaryBlue, size: 24),
            ],
          ),
        ],
      ),
    );
  }

  // 📱 2. 메뉴 그리드 (첫 번째 이미지 스타일 - 흰색 배경 카드)
  Widget _buildMenuGrid() {
    return GridView.count(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      crossAxisCount: 2,
      childAspectRatio: 1.3,
      mainAxisSpacing: 16,
      crossAxisSpacing: 16,
      children: [
        _buildMenuCard("내 약", LucideIcons.pill, AppTheme.primaryBlue, () {
          Navigator.push(
            context,
            MaterialPageRoute(
              builder: (context) => MyMedsPage(userId: widget.userId),
            ),
          );
        }),
        _buildMenuCard("복용약 등록", LucideIcons.plusCircle, Colors.teal, () {
          Navigator.push(
            context,
            MaterialPageRoute(
                builder: (context) => CameraScreen(userId: widget.userId)),
          ).then((value) {
            if (value == true) _fetchUserMedications();
          });
        }),
        _buildMenuCard("리포트 (PDF)", LucideIcons.fileText, Colors.orange, () {
          Navigator.push(
              context,
              MaterialPageRoute(
                  builder: (context) => HealthReportPage(
                      userId: widget.userId,
                      userName: displayName,
                      meds: registeredMeds)));
        }),
        _buildMenuCard("약 검색", LucideIcons.search, Colors.blue, () {
          Navigator.push(
              context,
              MaterialPageRoute(
                  builder: (context) => SearchPage(userId: widget.userId)));
        }),
      ],
    );
  }

  Widget _buildMenuCard(
      String title, IconData icon, Color color, VoidCallback onTap) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(20),
          boxShadow: [
            BoxShadow(
                color: Colors.black.withOpacity(0.02),
                blurRadius: 10,
                offset: const Offset(0, 4))
          ],
        ),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(icon, color: color, size: 28),
            const SizedBox(height: 10),
            Text(title,
                style:
                    const TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
          ],
        ),
      ),
    );
  }

  // 📝 3. 체크리스트 섹션 (기존 UI 유지)
  Widget _buildChecklistSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text("복약 체크리스트",
            style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
        const SizedBox(height: 12),
        Container(
          padding: const EdgeInsets.all(8),
          decoration: BoxDecoration(
              color: Colors.white, borderRadius: BorderRadius.circular(24)),
          child: ListView.separated(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            itemCount: registeredMeds.length,
            separatorBuilder: (context, index) =>
                const Divider(height: 1, color: Color(0xFFF1F5F9)),
            itemBuilder: (context, index) {
              final med = registeredMeds[index];
              return ListTile(
                leading: GestureDetector(
                  onTap: () {
                    setState(() {
                      registeredMeds[index]["isChecked"] =
                          !registeredMeds[index]["isChecked"];
                    });
                  },
                  child: Icon(
                    med["isChecked"]
                        ? LucideIcons.checkCircle2
                        : LucideIcons.circle,
                    color: med["isChecked"]
                        ? AppTheme.primaryBlue
                        : Colors.grey[300],
                  ),
                ),
                title: Text(med["name"],
                    style: const TextStyle(
                        fontWeight: FontWeight.w600, fontSize: 14)),
                subtitle:
                    Text(med["time"], style: const TextStyle(fontSize: 12)),
              );
            },
          ),
        ),
      ],
    );
  }
}
