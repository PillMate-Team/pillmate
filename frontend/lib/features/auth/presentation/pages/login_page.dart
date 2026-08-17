import 'package:flutter/material.dart';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/session/session_manager.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';
import 'package:pillmate_flutter/main.dart';
import 'package:pillmate_flutter/features/auth/presentation/pages/signup_page.dart';
import 'package:http/http.dart' as http; // 💡 http 패키지 추가
import 'dart:convert'; // 💡 json 인코딩/디코딩을 위해 추가

class LoginPage extends StatefulWidget {
  const LoginPage({super.key});

  @override
  State<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends State<LoginPage> {
  final TextEditingController _emailController = TextEditingController();
  final TextEditingController _passwordController = TextEditingController();
  bool _isPasswordVisible = false;

  // 💡 실제 백엔드 연동을 위한 로그인 함수
  Future<void> _handleLogin() async {
    final email = _emailController.text.trim();
    final password = _passwordController.text;

    if (email.isEmpty || password.isEmpty) {
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text("이메일과 비밀번호를 입력해주세요.")));
      return;
    }

    try {
      // 1. 서버에 로그인 요청 (실제 백엔드 API 주소 확인 필요)
      final response = await http.post(
        Uri.parse('http://192.168.55.70:8000/auth/login'), // 백엔드 로그인 엔드포인트
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'email': email,
          'password': password,
        }),
      );

      if (!mounted) return;

      if (response.statusCode == 200) {
        // 2. 응답 데이터에서 'name' 추출 (서버 응답 구조에 맞게 수정 필요)

        final responseData = jsonDecode(utf8.decode(response.bodyBytes));
        final user = responseData['user'] as Map<String, dynamic>;
        final int userId = user['id'] as int;
        final String userName = user['name'] ?? "사용자";

        await SessionManager.saveUser(userId: userId, userName: userName);
        if (!mounted) return;

        // 3. 성공 시 이름을 들고 메인 화면으로 이동
        Navigator.pushAndRemoveUntil(
          context,
          MaterialPageRoute(
            builder: (context) =>
                MainScreen(userId: userId, userName: userName),
          ),
          (route) => false,
        );
      } else {
        final responseData = jsonDecode(utf8.decode(response.bodyBytes));
        final detail = responseData['detail'] ?? "이메일 또는 비밀번호를 확인하세요.";
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text("로그인 실패: $detail")));
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("서버에 연결할 수 없습니다. 백엔드 실행 상태를 확인해주세요.")),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(LucideIcons.arrowLeft, color: Colors.black87),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text("PillMate",
            style: TextStyle(
                color: AppTheme.primaryBlue,
                fontWeight: FontWeight.bold,
                fontSize: 20)),
        centerTitle: true,
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 24.0),
          child: Column(
            children: [
              const SizedBox(height: 60),
              // 이메일 입력
              Container(
                decoration: BoxDecoration(
                    color: const Color(0xFFEFF4FF),
                    borderRadius: BorderRadius.circular(16)),
                child: TextField(
                  controller: _emailController,
                  decoration: const InputDecoration(
                      hintText: "이메일을 입력해주세요",
                      prefixIcon: Icon(LucideIcons.mail, size: 20),
                      border: InputBorder.none,
                      contentPadding: EdgeInsets.all(16)),
                ),
              ),
              const SizedBox(height: 16),
              // 비밀번호 입력
              Container(
                decoration: BoxDecoration(
                    color: const Color(0xFFEFF4FF),
                    borderRadius: BorderRadius.circular(16)),
                child: TextField(
                  controller: _passwordController,
                  obscureText: !_isPasswordVisible,
                  decoration: InputDecoration(
                    hintText: "비밀번호를 입력해주세요",
                    prefixIcon: const Icon(LucideIcons.lock, size: 20),
                    suffixIcon: IconButton(
                        icon: Icon(
                            _isPasswordVisible
                                ? LucideIcons.eye
                                : LucideIcons.eyeOff,
                            size: 20),
                        onPressed: () => setState(
                            () => _isPasswordVisible = !_isPasswordVisible)),
                    border: InputBorder.none,
                    contentPadding: const EdgeInsets.all(16),
                  ),
                ),
              ),
              const SizedBox(height: 24),
              // 로그인 버튼
              SizedBox(
                width: double.infinity,
                height: 56,
                child: ElevatedButton(
                  onPressed: _handleLogin, // 수정된 함수 연결
                  style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF00649B),
                      shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(28))),
                  child: const Text("로그인",
                      style: TextStyle(
                          color: Colors.white,
                          fontSize: 16,
                          fontWeight: FontWeight.bold)),
                ),
              ),
              const SizedBox(height: 28),

              // 5️⃣ "또는 다음으로 계속" 구분선
              Row(
                children: [
                  Expanded(
                      child: Divider(color: Colors.grey[200], thickness: 1)),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 12.0),
                    child: Text(
                      "또는 다음으로 계속",
                      style: TextStyle(color: Colors.grey[400], fontSize: 12),
                    ),
                  ),
                  Expanded(
                      child: Divider(color: Colors.grey[200], thickness: 1)),
                ],
              ),
              const SizedBox(height: 24),

              // 6️⃣ 네이버 로그인 버튼
              SizedBox(
                width: double.infinity,
                height: 54,
                child: ElevatedButton(
                  onPressed: () {},
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF03C75A), // 네이버 고유 그린
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(27),
                    ),
                    elevation: 0,
                  ),
                  child: const Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Text(
                        "N",
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 20,
                          fontWeight: FontWeight.w900,
                          fontFamily: 'Arial', // 네이버 심볼 느낌 폰트 적용
                        ),
                      ),
                      SizedBox(width: 12),
                      Text(
                        "네이버로 로그인",
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 15,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 14),

              // 7️⃣ 카카오 로그인 버튼
              SizedBox(
                width: double.infinity,
                height: 54,
                child: ElevatedButton(
                  onPressed: () {},
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFFFEE500), // 카카오 고유 옐로우
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(27),
                    ),
                    elevation: 0,
                  ),
                  child: const Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(LucideIcons.messageCircle,
                          color: Colors.black87, size: 18),
                      SizedBox(width: 12),
                      Text(
                        "카카오로 로그인",
                        style: TextStyle(
                          color: Colors.black87,
                          fontSize: 15,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 40),

              // 8️⃣ 하단 회원가입 안내 문구
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    "계정이 없으신가요? ",
                    style: TextStyle(color: Colors.grey[600], fontSize: 13),
                  ),
                  GestureDetector(
                    onTap: () {
                      Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (context) => const SignupPage(),
                        ),
                      );
                    },
                    child: const Text(
                      "회원가입",
                      style: TextStyle(
                        color: AppTheme.primaryBlue,
                        fontWeight: FontWeight.bold,
                        fontSize: 13,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 20),
            ],
          ),
        ),
      ),
    );
  }
}
