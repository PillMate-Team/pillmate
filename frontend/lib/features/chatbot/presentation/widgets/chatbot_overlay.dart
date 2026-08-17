import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';

// 구조화 답변 섹션 설정
class _SectionConfig {
  final String title;
  final String? value;
  final IconData icon;
  final Color color;
  const _SectionConfig({
    required this.title,
    required this.value,
    required this.icon,
    required this.color,
  });
}

class ChatBotOverlay extends StatefulWidget {
  final int userId;
  final List<dynamic> myMeds;
  final String userName;

  const ChatBotOverlay({
    super.key,
    required this.userId,
    required this.myMeds,
    required this.userName,
  });

  @override
  State<ChatBotOverlay> createState() => _ChatBotOverlayState();
}

class _ChatBotOverlayState extends State<ChatBotOverlay> {
  bool _isOpen = false;
  bool _isTyping = false;
  final TextEditingController _messageController = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  final List<Map<String, dynamic>> _messages = [
    {
      "role": "ai",
      "content":
          "안녕하세요! PillMate AI 상담사입니다. 궁금한 점을 물어보시면 약물 상호작용과 안전성을 분석해 드릴게요.",
    },
  ];

  void _toggleChat() => setState(() => _isOpen = !_isOpen);

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
            _scrollController.position.maxScrollExtent,
            duration: const Duration(milliseconds: 300),
            curve: Curves.easeOut);
      }
    });
  }

  Future<void> _sendMessage() async {
    final text = _messageController.text.trim();
    if (text.isEmpty) return;

    setState(() {
      _messages.add({"role": "user", "content": text});
      _messageController.clear();
      _isTyping = true;
    });
    _scrollToBottom();

    final patientContext = {
      "user_name": widget.userName,
      "current_medications": widget.myMeds.map((med) {
        return {
          "name": med['name'] ?? med['drug_name'] ?? "",
          if (med['time'] != null) "time": med['time'],
        };
      }).toList(),
    };

    try {
      final response = await http.post(
        Uri.parse('http://192.168.55.70:8001/chat/medication-advice'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          "user_id": widget.userId,
          "message": text,
          "patient_context": patientContext,
          "conversation_history": _messages
              .map((msg) => {
                    "role": msg['role'] == "ai" ? "assistant" : "user",
                    "content": msg['content'],
                  })
              .toList(),
          "include_structured_response": true,
          "save_history": false,
        }),
      );

      if (response.statusCode == 200) {
        final Map<String, dynamic> data =
            jsonDecode(utf8.decode(response.bodyBytes));
        String aiAnswer = data['answer'] ?? "";

        String riskLevel = "알 수 없음";
        if (aiAnswer.contains("위험")) {
          riskLevel = "위험";
        } else if (aiAnswer.contains("주의")) {
          riskLevel = "주의";
        } else if (aiAnswer.contains("안전")) {
          riskLevel = "안전";
        }

        setState(() {
          _messages.add({
            "role": "ai",
            "content": aiAnswer,
            "risk_level": riskLevel,
            "safety_notice": data['safety_notice'],
            "danger_symptoms": data['danger_symptoms'],
            "structured_answer": data['structured_answer'],
            "drug_check": data['drug_check'],
          });
          _isTyping = false;
        });
      }
    } catch (e) {
      setState(() {
        _messages.add({"role": "ai", "content": "서버와 연결할 수 없습니다."});
        _isTyping = false;
      });
    }
    _scrollToBottom();
  }

  // ══════════════════════════════════════════════════════════════════
  //  카드 위젯
  // ══════════════════════════════════════════════════════════════════

  /// 분석 결과 카드 (안전 / 주의 / 위험)
  Widget _buildRiskLevelCard(String level) {
    final Color borderColor;
    final Color bgColor;
    final Color textColor;
    final IconData icon;
    final String label;

    if (level == '위험') {
      borderColor = Colors.red.shade400;
      bgColor = Colors.red.shade50;
      textColor = Colors.red.shade700;
      icon = Icons.dangerous_outlined;
      label = '⛔ 위험';
    } else if (level == '주의') {
      borderColor = Colors.orange.shade400;
      bgColor = Colors.orange.shade50;
      textColor = Colors.orange.shade700;
      icon = Icons.warning_amber_rounded;
      label = '⚠️ 주의';
    } else if (level == '안전') {
      borderColor = Colors.green.shade400;
      bgColor = Colors.green.shade50;
      textColor = Colors.green.shade700;
      icon = Icons.check_circle_outline;
      label = '✅ 안전';
    } else {
      return const SizedBox.shrink();
    }

    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        color: bgColor,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: borderColor),
      ),
      child: Row(
        children: [
          Icon(icon, color: textColor, size: 22),
          const SizedBox(width: 10),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('분석 결과',
                  style: TextStyle(
                      fontSize: 10,
                      color: textColor.withValues(alpha: 0.7))),
              Text(label,
                  style: TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.bold,
                      color: textColor)),
            ],
          ),
        ],
      ),
    );
  }

  /// 구조화 답변 — 섹션별 카드
  Widget _buildStructuredAnswer(Map<String, dynamic> answer) {
    final sections = [
      _SectionConfig(
        title: '확인한 환자 상태',
        value: answer['patient_status']?.toString(),
        icon: Icons.person_outline,
        color: AppTheme.primaryBlue,
      ),
      _SectionConfig(
        title: '주의해야 할 점',
        value: answer['cautions']?.toString(),
        icon: Icons.warning_amber_outlined,
        color: Colors.orange.shade700,
      ),
      _SectionConfig(
        title: '고려할 수 있는 약 · 성분',
        value: answer['possible_ingredients_or_medicines']?.toString(),
        icon: LucideIcons.pill,
        color: Colors.teal.shade600,
      ),
      _SectionConfig(
        title: '피해야 할 약 또는 조합',
        value: answer['harmful_combinations']?.toString(),
        icon: Icons.block_outlined,
        color: Colors.red.shade600,
      ),
      _SectionConfig(
        title: '상담이 필요한 경우',
        value: answer['when_to_consult']?.toString(),
        icon: Icons.medical_services_outlined,
        color: Colors.purple.shade600,
      ),
    ];

    final validSections =
        sections.where((s) => s.value != null && s.value!.trim().isNotEmpty);
    if (validSections.isEmpty) return const SizedBox.shrink();

    return Column(
      children: validSections.map(_buildSectionCard).toList(),
    );
  }

  Widget _buildSectionCard(_SectionConfig s) {
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 8),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border(left: BorderSide(color: s.color, width: 4)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.04),
            blurRadius: 6,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(s.icon, color: s.color, size: 15),
                const SizedBox(width: 6),
                Text(s.title,
                    style: TextStyle(
                        fontWeight: FontWeight.bold,
                        fontSize: 12,
                        color: s.color)),
              ],
            ),
            const SizedBox(height: 6),
            Text(s.value!,
                style: const TextStyle(
                    fontSize: 13, color: Colors.black87, height: 1.5)),
          ],
        ),
      ),
    );
  }

  /// 안전 주의사항 카드 (노란/앰버)
  Widget _buildSafetyNotice(String notice) {
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 8),
      decoration: BoxDecoration(
        color: Colors.amber.shade50,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: Colors.amber.shade400),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: double.infinity,
            padding:
                const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
            decoration: BoxDecoration(
              color: Colors.amber.shade100,
              borderRadius: const BorderRadius.only(
                  topLeft: Radius.circular(14),
                  topRight: Radius.circular(14)),
            ),
            child: Row(
              children: [
                Icon(Icons.info_outline,
                    color: Colors.amber.shade800, size: 16),
                const SizedBox(width: 8),
                Text('안전 주의사항',
                    style: TextStyle(
                        fontWeight: FontWeight.bold,
                        fontSize: 12,
                        color: Colors.amber.shade800)),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.all(12),
            child: Text(notice,
                style: const TextStyle(
                    fontSize: 13, color: Colors.black87, height: 1.5)),
          ),
        ],
      ),
    );
  }

  /// 주의 증상 카드 (빨강)
  Widget _buildDangerSymptomCards(List<dynamic> symptoms) {
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 8),
      decoration: BoxDecoration(
        color: Colors.red.shade50,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: Colors.red.shade300),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // 헤더
          Container(
            width: double.infinity,
            padding:
                const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
            decoration: BoxDecoration(
              color: Colors.red.shade100,
              borderRadius: const BorderRadius.only(
                  topLeft: Radius.circular(14),
                  topRight: Radius.circular(14)),
            ),
            child: Row(
              children: [
                const Text('⚠️', style: TextStyle(fontSize: 14)),
                const SizedBox(width: 8),
                Text('주의해야 할 증상',
                    style: TextStyle(
                        fontWeight: FontWeight.bold,
                        fontSize: 12,
                        color: Colors.red.shade700)),
              ],
            ),
          ),
          // 증상 목록
          Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              children: symptoms.map((s) {
                return Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Padding(
                        padding: const EdgeInsets.only(top: 5),
                        child: Icon(Icons.circle,
                            color: Colors.red.shade400, size: 6),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(s['keyword']?.toString() ?? '',
                                style: TextStyle(
                                    fontWeight: FontWeight.bold,
                                    fontSize: 13,
                                    color: Colors.red.shade700)),
                            const SizedBox(height: 2),
                            Text(s['guidance']?.toString() ?? '',
                                style: const TextStyle(
                                    fontSize: 12,
                                    color: Colors.black87,
                                    height: 1.4)),
                          ],
                        ),
                      ),
                    ],
                  ),
                );
              }).toList(),
            ),
          ),
        ],
      ),
    );
  }

  // ══════════════════════════════════════════════════════════════════
  //  메시지 목록
  // ══════════════════════════════════════════════════════════════════

  Widget _buildMessageList() {
    return ListView.builder(
      controller: _scrollController,
      padding: const EdgeInsets.all(16),
      itemCount: _messages.length,
      itemBuilder: (context, index) {
        final msg = _messages[index];
        final isUser = msg['role'] == "user";
        final hasStructured = msg['structured_answer'] != null;

        return Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Column(
            crossAxisAlignment:
                isUser ? CrossAxisAlignment.end : CrossAxisAlignment.start,
            children: [
              // ── 말풍선 (구조화 답변이 있는 AI 메시지는 숨김) ────────
              if (isUser || !hasStructured)
                Align(
                  alignment: isUser
                      ? Alignment.centerRight
                      : Alignment.centerLeft,
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                        horizontal: 14, vertical: 11),
                    decoration: BoxDecoration(
                      color: isUser ? AppTheme.primaryBlue : Colors.white,
                      borderRadius: BorderRadius.circular(18),
                      boxShadow: isUser
                          ? null
                          : [
                              BoxShadow(
                                color: Colors.black.withValues(alpha: 0.07),
                                blurRadius: 8,
                                offset: const Offset(0, 2),
                              ),
                            ],
                    ),
                    constraints: BoxConstraints(
                        maxWidth: MediaQuery.of(context).size.width * 0.78),
                    child: Text(
                      msg['content'],
                      style: TextStyle(
                          color: isUser ? Colors.white : Colors.black87,
                          fontSize: 14,
                          height: 1.4),
                    ),
                  ),
                ),

              // ── AI 카드 영역 ───────────────────────────────────────
              if (!isUser) ...[
                const SizedBox(height: 8),

                // 분석 결과 카드
                if (msg['risk_level'] != null &&
                    msg['risk_level'] != '알 수 없음')
                  _buildRiskLevelCard(msg['risk_level']),

                // 구조화 섹션 카드들
                if (hasStructured)
                  _buildStructuredAnswer(
                      Map<String, dynamic>.from(msg['structured_answer'])),

                // 안전 주의사항 카드
                if (msg['safety_notice'] != null)
                  _buildSafetyNotice(msg['safety_notice']),

                // 주의 증상 카드 — 실제 항목이 있을 때만 표시
                if (msg['danger_symptoms'] != null &&
                    (msg['danger_symptoms'] as List).isNotEmpty)
                  _buildDangerSymptomCards(msg['danger_symptoms']),
              ],
            ],
          ),
        );
      },
    );
  }

  // ══════════════════════════════════════════════════════════════════
  //  build
  // ══════════════════════════════════════════════════════════════════

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final screenWidth = MediaQuery.of(context).size.width;
        final panelWidth = screenWidth < 390 ? screenWidth - 40 : 350.0;
        final panelHeight =
            (constraints.maxHeight - 140).clamp(280.0, 500.0);

        return Stack(
          children: [
            if (_isOpen)
              Positioned(
                bottom: 100,
                right: 20,
                child: Material(
                  elevation: 20,
                  borderRadius: BorderRadius.circular(25),
                  child: Container(
                    width: panelWidth,
                    height: panelHeight,
                    decoration: BoxDecoration(
                        color: AppTheme.backgroundSlate,
                        borderRadius: BorderRadius.circular(25)),
                    child: Column(
                      children: [
                        _buildChatHeader(),
                        Expanded(child: _buildMessageList()),
                        if (_isTyping) _buildTypingIndicator(),
                        _buildInputArea(),
                      ],
                    ),
                  ),
                ),
              ),
            Positioned(
              bottom: 30,
              right: 20,
              child: FloatingActionButton(
                onPressed: _toggleChat,
                backgroundColor:
                    _isOpen ? Colors.white : AppTheme.primaryBlue,
                child: Icon(
                    _isOpen ? LucideIcons.x : LucideIcons.messageCircle,
                    color:
                        _isOpen ? AppTheme.primaryBlue : Colors.white),
              ),
            ),
          ],
        );
      },
    );
  }

  Widget _buildChatHeader() => Container(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 15),
      decoration: const BoxDecoration(
          color: AppTheme.primaryBlue,
          borderRadius: BorderRadius.only(
              topLeft: Radius.circular(25),
              topRight: Radius.circular(25))),
      child: const Row(children: [
        CircleAvatar(
            backgroundColor: Colors.white24,
            child: Icon(LucideIcons.bot, color: Colors.white, size: 20)),
        SizedBox(width: 12),
        Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text("PillMate AI 상담사",
              style: TextStyle(
                  color: Colors.white,
                  fontWeight: FontWeight.bold,
                  fontSize: 16)),
          Text("온라인",
              style: TextStyle(color: Colors.white70, fontSize: 11))
        ])
      ]));

  Widget _buildTypingIndicator() => Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: Align(
          alignment: Alignment.centerLeft,
          child: Container(
              padding:
                  const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(15),
                  boxShadow: [
                    BoxShadow(
                        color: Colors.black.withValues(alpha: 0.06),
                        blurRadius: 6,
                        offset: const Offset(0, 2))
                  ]),
              child: const Row(mainAxisSize: MainAxisSize.min, children: [
                SizedBox(
                    width: 12,
                    height: 12,
                    child: CircularProgressIndicator(
                        strokeWidth: 2, color: AppTheme.primaryBlue)),
                SizedBox(width: 8),
                Text("AI가 생각 중입니다...",
                    style: TextStyle(fontSize: 12, color: Colors.grey))
              ]))));

  Widget _buildInputArea() => Container(
      padding: const EdgeInsets.all(12),
      decoration: const BoxDecoration(
          color: Colors.white,
          border:
              Border(top: BorderSide(color: AppTheme.secondaryBlue)),
          borderRadius: BorderRadius.only(
              bottomLeft: Radius.circular(25),
              bottomRight: Radius.circular(25))),
      child: Row(children: [
        Expanded(
            child: TextField(
                controller: _messageController,
                decoration: InputDecoration(
                    hintText: "궁금한 것을 물어보세요...",
                    filled: true,
                    fillColor: AppTheme.backgroundSlate,
                    border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(25),
                        borderSide: BorderSide.none),
                    contentPadding: const EdgeInsets.symmetric(
                        horizontal: 16, vertical: 10)),
                onSubmitted: (_) => _sendMessage())),
        const SizedBox(width: 8),
        GestureDetector(
            onTap: _sendMessage,
            child: const CircleAvatar(
                backgroundColor: AppTheme.primaryBlue,
                child: Icon(LucideIcons.send,
                    color: Colors.white, size: 18)))
      ]));
}
