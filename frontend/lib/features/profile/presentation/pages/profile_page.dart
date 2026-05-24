import 'package:flutter/material.dart';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';
import 'package:pillmate_flutter/core/session/session_manager.dart';
import 'package:pillmate_flutter/features/auth/presentation/pages/login_page.dart';

class MyProfilePage extends StatefulWidget {
  final int userId;
  final String? userName;

  const MyProfilePage({super.key, required this.userId, this.userName});

  @override
  State<MyProfilePage> createState() => _MyProfilePageState();
}

class _MyProfilePageState extends State<MyProfilePage> {
  Map<String, dynamic>? userData;
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _fetchUserInfo();
  }

  Future<void> _fetchUserInfo() async {
    final url = Uri.parse('http://10.0.2.2:8000/users/${widget.userId}');
    try {
      final response = await http.get(url);
      if (response.statusCode == 200) {
        setState(() {
          userData = jsonDecode(utf8.decode(response.bodyBytes));
          _isLoading = false;
        });
      }
    } catch (e) {
      setState(() => _isLoading = false);
    }
  }

  // 1. 로그아웃 기능
  Future<void> _handleLogout() async {
    await SessionManager.clear();
    if (!mounted) return;
    Navigator.of(context).pushAndRemoveUntil(
      MaterialPageRoute(builder: (context) => const LoginPage()),
      (route) => false,
    );
  }

  // 2. 계정 삭제 기능
  Future<void> _handleDeleteAccount() async {
    // 1. 유저 ID 가져오기 (현재 코드에서 userData를 통해 이미 받아오고 있음)
    final userId = userData?['id'];

    if (userId == null) {
      print("유저 ID를 찾을 수 없습니다.");
      return;
    }

    bool? confirm = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text("계정 삭제"),
        content: const Text("정말 계정을 삭제하시겠습니까? 모든 데이터가 사라집니다."),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(context, false),
              child: const Text("취소")),
          TextButton(
              onPressed: () => Navigator.pop(context, true),
              child: const Text("삭제", style: TextStyle(color: Colors.red))),
        ],
      ),
    );

    if (confirm == true) {
      try {
        // 2. 실제 API 호출 (하드코딩된 '7' 대신 동적인 userId 사용)
        final url = Uri.parse('http://10.0.2.2:8000/users/$userId');
        final response = await http.delete(url);

        if (response.statusCode == 204) {
          // 204는 성공적인 삭제를 의미함
          if (mounted) {
            await SessionManager.clear();
            // 3. 삭제 성공 시 로그인 화면으로 이동
            Navigator.of(context).pushAndRemoveUntil(
              MaterialPageRoute(builder: (context) => const LoginPage()),
              (route) => false,
            );
          }
        } else {
          print("삭제 실패: ${response.statusCode}");
        }
      } catch (e) {
        print("삭제 요청 중 에러 발생: $e");
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_isLoading) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }

    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
          title: const Text("내 정보"),
          backgroundColor: Colors.white,
          elevation: 0),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          children: [
            Row(
              children: [
                const CircleAvatar(
                    radius: 40, child: Icon(LucideIcons.user, size: 40)),
                const SizedBox(width: 20),
                Text("${userData?['name'] ?? widget.userName ?? '사용자'} 님",
                    style: const TextStyle(
                        fontSize: 22, fontWeight: FontWeight.bold)),
              ],
            ),
            const SizedBox(height: 40),
            _buildInfoRow(LucideIcons.calendar, "생년월일",
                "${userData?['birth_year'] ?? '정보없음'}년생"),
            _buildInfoRow(LucideIcons.users, "성별",
                userData?['gender'] == 'man' ? '남성' : '여성'),
            const Divider(height: 40),
            _buildSectionTitle("의료정보 관리", LucideIcons.activity),
            _buildInfoRow(LucideIcons.alertCircle, "기저질환",
                userData?['chronic_diseases'] ?? "없음"),
            _buildInfoRow(
                LucideIcons.shield, "알레르기", userData?['allergies'] ?? "없음"),

            // 💡 로그아웃 및 계정 삭제 버튼 영역 추가
            const SizedBox(height: 50),
            _buildAccountActionButton(
              text: "로그아웃",
              icon: LucideIcons.logOut,
              color: Colors.blueGrey,
              onTap: _handleLogout,
            ),
            _buildAccountActionButton(
              text: "계정 삭제",
              icon: LucideIcons.trash2,
              color: Colors.redAccent,
              onTap: _handleDeleteAccount,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildAccountActionButton(
      {required String text,
      required IconData icon,
      required Color color,
      required VoidCallback onTap}) {
    return InkWell(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 16.0),
        child: Row(
          children: [
            Icon(icon, size: 20, color: color),
            const SizedBox(width: 12),
            Text(text,
                style: TextStyle(
                    fontSize: 16, color: color, fontWeight: FontWeight.w600)),
          ],
        ),
      ),
    );
  }

  Widget _buildInfoRow(IconData icon, String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 12),
      child: Row(
        children: [
          Icon(icon, color: Colors.grey, size: 18),
          const SizedBox(width: 12),
          Text(label, style: const TextStyle(color: Colors.grey)),
          const Spacer(),
          Text(value, style: const TextStyle(fontWeight: FontWeight.bold)),
        ],
      ),
    );
  }

  Widget _buildSectionTitle(String title, IconData icon) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Row(
        children: [
          Icon(icon, size: 20),
          const SizedBox(width: 8),
          Text(title,
              style:
                  const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
        ],
      ),
    );
  }
}
