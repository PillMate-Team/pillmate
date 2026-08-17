import 'package:flutter/material.dart';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';

class SignupPage extends StatefulWidget {
  const SignupPage({super.key});

  @override
  State<SignupPage> createState() => _SignupPageState();
}

class _SignupPageState extends State<SignupPage> {
  final _nameController = TextEditingController();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  final _confirmPasswordController = TextEditingController();
  final _diseaseController = TextEditingController();
  final _allergyController = TextEditingController();
  final _birthYearController = TextEditingController();
  String _selectedGender = '남성';

  bool _isTermsChecked = false;

  // 기저질환 선택 상태 관리
  final List<String> _diseases = ["고혈압", "당뇨", "고지혈증", "천식"];
  final List<String> _selectedDiseases = [];

  // 알레르기 선택 상태 관리
  final List<String> _allergies = ["항생제", "견과류", "갑각류", "유당불내증"];
  final List<String> _selectedAllergies = [];
  bool _isSubmitting = false;

  String? _joinValues(TextEditingController controller, List<String> selected) {
    final values = <String>[
      ...selected,
      ...controller.text
          .split(',')
          .map((value) => value.trim())
          .where((value) => value.isNotEmpty),
    ];

    if (values.isEmpty) return null;
    return values.toSet().join(', ');
  }

  Future<void> _handleSignup() async {
    final name = _nameController.text.trim();
    final email = _emailController.text.trim();
    final password = _passwordController.text;
    final confirmPassword = _confirmPasswordController.text;

    if (name.isEmpty || email.isEmpty || password.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("이름, 이메일, 비밀번호를 입력해주세요.")),
      );
      return;
    }

    if (password != confirmPassword) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("비밀번호가 일치하지 않습니다.")),
      );
      return;
    }

    setState(() => _isSubmitting = true);

    try {
      final response = await http.post(
        Uri.parse('http://192.168.55.70:8000/users'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'name': _nameController.text.trim(),
          'email': _emailController.text.trim(),
          'password': _passwordController.text,
          'birth_year': int.tryParse(_birthYearController.text) ??
              1990, // 입력받은 값, 없으면 1990
          'gender': _selectedGender, // 선택한 값
          'allergies':
              _joinValues(_allergyController, _selectedAllergies) ?? "",
          'chronic_diseases':
              _joinValues(_diseaseController, _selectedDiseases) ?? "",
          'current_conditions': "없음", // 이것도 추후 필요하면 입력 필드 추가
        }),
      );

      if (!mounted) return;

      if (response.statusCode == 201) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text("회원가입이 완료되었습니다! 로그인해주세요."),
            backgroundColor: AppTheme.primaryBlue,
            duration: Duration(seconds: 2),
          ),
        );
        Navigator.pop(context);
        return;
      }

      final responseData = jsonDecode(utf8.decode(response.bodyBytes));
      final detail = responseData['detail'] ?? "회원가입에 실패했습니다.";
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text("회원가입 실패: $detail")),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("서버에 연결할 수 없습니다. 백엔드 실행 상태를 확인해주세요.")),
      );
    } finally {
      if (mounted) {
        setState(() => _isSubmitting = false);
      }
    }
  }

  @override
  void dispose() {
    _nameController.dispose();
    _emailController.dispose();
    _passwordController.dispose();
    _confirmPasswordController.dispose();
    _diseaseController.dispose();
    _allergyController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: AppBar(
        backgroundColor: const Color(0xFFF8FAFC),
        elevation: 0,
        leading: IconButton(
          icon: const Icon(LucideIcons.arrowLeft, color: Colors.black87),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text(
          "PillMate",
          style: TextStyle(
              color: AppTheme.primaryBlue,
              fontWeight: FontWeight.bold,
              fontSize: 18),
        ),
        centerTitle: true,
      ),
      body: SingleChildScrollView(
        physics: const BouncingScrollPhysics(),
        padding: const EdgeInsets.symmetric(horizontal: 24.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const SizedBox(height: 10),
            const Text("계정 만들기",
                style: TextStyle(
                    fontSize: 26,
                    fontWeight: FontWeight.bold,
                    color: Colors.black)),
            const SizedBox(height: 4),
            Text("필메이트와 함께 건강 관리를 시작해보세요.",
                style: TextStyle(fontSize: 14, color: Colors.grey[500])),
            const SizedBox(height: 28),

            // 기본 정보 입력란들
            _buildInputOutlineField(
                controller: _nameController,
                hintText: "이름",
                icon: LucideIcons.user),
            const SizedBox(height: 14),
            _buildInputOutlineField(
                controller: _emailController,
                hintText: "이메일",
                icon: LucideIcons.mail),
            const SizedBox(height: 14),
            _buildInputOutlineField(
                controller: _passwordController,
                hintText: "비밀번호",
                icon: LucideIcons.lock,
                isObscure: true),
            const SizedBox(height: 14),
            _buildInputOutlineField(
                controller: _confirmPasswordController,
                hintText: "비밀번호 확인",
                icon: LucideIcons.lock,
                isObscure: true),
            const SizedBox(height: 14),

            // [추가] 생년월일 입력 필드
            _buildInputOutlineField(
                controller: _birthYearController,
                hintText: "출생 연도 (예: 1995)",
                icon: LucideIcons.calendar),
            const SizedBox(height: 14),

            // [추가] 성별 선택 버튼
            const Text("성별",
                style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
            const SizedBox(height: 8),
            Row(
              children: [
                _buildGenderChip("남성"),
                const SizedBox(width: 12),
                _buildGenderChip("여성"),
              ],
            ),
            const SizedBox(height: 20),

            // 기저질환 입력 및 태그
            _buildInputOutlineField(
                controller: _diseaseController,
                hintText: "기저질환 (예: 고혈압, 당뇨 등)",
                icon: LucideIcons.activity),
            const SizedBox(height: 10),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: _diseases.map((disease) {
                final isSelected = _selectedDiseases.contains(disease);
                return _buildChip(
                  label: "#$disease",
                  isSelected: isSelected,
                  onTap: () {
                    setState(() {
                      isSelected
                          ? _selectedDiseases.remove(disease)
                          : _selectedDiseases.add(disease);
                    });
                  },
                );
              }).toList(),
            ),
            const SizedBox(height: 14),

            // 알레르기 입력 및 태그
            _buildInputOutlineField(
                controller: _allergyController,
                hintText: "알레르기 정보 (예: 항생제, 견과류 등)",
                icon: LucideIcons.alertCircle),
            const SizedBox(height: 10),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: _allergies.map((allergy) {
                final isSelected = _selectedAllergies.contains(allergy);
                return _buildChip(
                  label: "#$allergy",
                  isSelected: isSelected,
                  onTap: () {
                    setState(() {
                      isSelected
                          ? _selectedAllergies.remove(allergy)
                          : _selectedAllergies.add(allergy);
                    });
                  },
                );
              }).toList(),
            ),
            const SizedBox(height: 24),

            // 약관 동의 체크박스
            Row(
              children: [
                Checkbox(
                  value: _isTermsChecked,
                  activeColor: AppTheme.primaryBlue,
                  shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(4)),
                  onChanged: (val) {
                    setState(() => _isTermsChecked = val ?? false);
                  },
                ),
                Expanded(
                  child: RichText(
                    text: TextSpan(
                      text: "이용약관 ",
                      style: const TextStyle(
                          color: AppTheme.primaryBlue,
                          fontSize: 13,
                          fontWeight: FontWeight.bold),
                      children: [
                        TextSpan(
                            text: "및 ",
                            style: TextStyle(
                                color: Colors.grey[600],
                                fontWeight: FontWeight.normal)),
                        const TextSpan(
                            text: "개인정보 처리방침",
                            style: TextStyle(
                                color: AppTheme.primaryBlue,
                                fontWeight: FontWeight.bold)),
                        TextSpan(
                            text: "에 동의합니다",
                            style: TextStyle(
                                color: Colors.grey[600],
                                fontWeight: FontWeight.normal)),
                      ],
                    ),
                  ),
                )
              ],
            ),
            const SizedBox(height: 20),

            // 회원가입 완료 버튼
            SizedBox(
              width: double.infinity,
              height: 56,
              child: ElevatedButton(
                onPressed:
                    _isTermsChecked && !_isSubmitting ? _handleSignup : null,
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.primaryBlue,
                  disabledBackgroundColor: Colors.grey[300],
                  shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(16)),
                  elevation: 0,
                ),
                child: Text(
                  _isSubmitting ? "가입 중..." : "회원가입",
                  style: TextStyle(
                      color: _isTermsChecked ? Colors.white : Colors.grey[500],
                      fontSize: 16,
                      fontWeight: FontWeight.bold),
                ),
              ),
            ),
            const SizedBox(height: 24),

            // 하단 페이지 인디케이터 도트 바
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Container(
                    width: 40,
                    height: 4,
                    decoration: BoxDecoration(
                        color: AppTheme.primaryBlue.withOpacity(0.3),
                        borderRadius: BorderRadius.circular(2))),
                const SizedBox(width: 6),
                Container(
                    width: 12,
                    height: 4,
                    decoration: BoxDecoration(
                        color: Colors.grey[300],
                        borderRadius: BorderRadius.circular(2))),
                const SizedBox(width: 6),
                Container(
                    width: 12,
                    height: 4,
                    decoration: BoxDecoration(
                        color: Colors.grey[300],
                        borderRadius: BorderRadius.circular(2))),
              ],
            ),
            const SizedBox(height: 30),
          ],
        ),
      ),
    );
  }

  Widget _buildInputOutlineField({
    required TextEditingController controller,
    required String hintText,
    required IconData icon,
    bool isObscure = false,
  }) {
    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: const Color(0xFFE2E8F0), width: 1.5),
      ),
      child: TextField(
        controller: controller,
        obscureText: isObscure,
        decoration: InputDecoration(
          hintText: hintText,
          hintStyle: TextStyle(color: Colors.grey[400], fontSize: 14),
          prefixIcon: Icon(icon, color: Colors.grey[400], size: 20),
          border: InputBorder.none,
          contentPadding:
              const EdgeInsets.symmetric(vertical: 16, horizontal: 16),
        ),
      ),
    );
  }

  Widget _buildChip(
      {required String label,
      required bool isSelected,
      required VoidCallback onTap}) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
        decoration: BoxDecoration(
          color: isSelected
              ? AppTheme.primaryBlue.withOpacity(0.12)
              : const Color(0xFFEFF4FF),
          borderRadius: BorderRadius.circular(20),
          border: isSelected
              ? Border.all(color: AppTheme.primaryBlue, width: 1)
              : null,
        ),
        child: Text(
          label,
          style: TextStyle(
            color: isSelected ? AppTheme.primaryBlue : const Color(0xFF64748B),
            fontSize: 13,
            fontWeight: isSelected ? FontWeight.bold : FontWeight.w500,
          ),
        ),
      ),
    );
  }

  Widget _buildGenderChip(String gender) {
    final isSelected = _selectedGender == gender;
    return GestureDetector(
      onTap: () => setState(() => _selectedGender = gender),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
        decoration: BoxDecoration(
          color: isSelected
              ? AppTheme.primaryBlue.withOpacity(0.12)
              : Colors.white,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(
            color: isSelected ? AppTheme.primaryBlue : const Color(0xFFE2E8F0),
            width: 1.5,
          ),
        ),
        child: Text(
          gender,
          style: TextStyle(
            color: isSelected ? AppTheme.primaryBlue : Colors.grey[600],
            fontWeight: FontWeight.bold,
          ),
        ),
      ),
    );
  }
} //
