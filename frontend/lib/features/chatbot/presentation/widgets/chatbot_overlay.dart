import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';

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
        _scrollController.animateTo(_scrollController.position.maxScrollExtent,
            duration: const Duration(milliseconds: 300), curve: Curves.easeOut);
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
        Uri.parse('http://10.0.2.2:8001/chat/medication-advice'),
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

  // --- UI 위젯 ---

  Widget _buildRiskBadge(String level) {
    Color color = level == "위험"
        ? Colors.red
        : (level == "주의" ? Colors.orange : Colors.green);
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Text(
        "분석 결과: $level",
        style: TextStyle(
          color: color,
          fontSize: 13,
          fontWeight: FontWeight.bold,
        ),
      ),
    );
  }

  Widget _buildDangerSymptomCards(List<dynamic> symptoms) {
    return Container(
      margin: const EdgeInsets.only(top: 4, bottom: 12),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
          color: Colors.red.shade50,
          border: Border.all(color: Colors.red.shade200),
          borderRadius: BorderRadius.circular(12)),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        const Text("⚠️ 주의해야 할 증상",
            style: TextStyle(fontWeight: FontWeight.bold, color: Colors.red)),
        ...symptoms.map((s) => Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text("• ${s['keyword']}: ${s['guidance']}",
                  style: const TextStyle(fontSize: 13)),
            )),
      ]),
    );
  }

  Widget _buildSafetyNotice(String notice) {
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(top: 8, bottom: 10),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.yellow.shade50,
        border: Border.all(color: Colors.yellow.shade700),
        borderRadius: BorderRadius.circular(14),
      ),
      child: Text(
        notice,
        style: const TextStyle(fontSize: 13, color: Colors.black87),
      ),
    );
  }

  Widget _buildStructuredAnswer(Map<String, dynamic> answer) {
    final sections = <Map<String, String?>>[
      {"확인한 환자 상태": answer['patient_status']},
      {"주의해야 할 점": answer['cautions']},
      {"일반적으로 고려할 수 있는 성분/약": answer['possible_ingredients_or_medicines']},
      {"피해야 할 약 또는 조합": answer['harmful_combinations']},
      {"상담이 필요한 경우": answer['when_to_consult']},
    ];

    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(top: 8, bottom: 10),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: Colors.grey.shade200)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: sections
            .where((section) => section.values.first != null)
            .map((section) {
          final title = section.keys.first;
          final value = section.values.first?.toString().trim();
          if (value == null || value.isEmpty) return const SizedBox.shrink();
          return Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title,
                    style: const TextStyle(
                        fontWeight: FontWeight.bold, fontSize: 13)),
                const SizedBox(height: 4),
                Text(value, style: const TextStyle(fontSize: 13)),
              ],
            ),
          );
        }).toList(),
      ),
    );
  }

  Widget _buildMessageList() {
    return ListView.builder(
      controller: _scrollController,
      padding: const EdgeInsets.all(20),
      itemCount: _messages.length,
      itemBuilder: (context, index) {
        final msg = _messages[index];
        final isUser = msg['role'] == "user";

        return Column(
          crossAxisAlignment:
              isUser ? CrossAxisAlignment.end : CrossAxisAlignment.start,
          children: [
            Align(
              alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
              child: Container(
                margin: const EdgeInsets.only(bottom: 8),
                padding:
                    const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                decoration: BoxDecoration(
                  color:
                      isUser ? AppTheme.primaryBlue : AppTheme.backgroundSlate,
                  borderRadius: BorderRadius.circular(18),
                ),
                constraints: BoxConstraints(
                    maxWidth: MediaQuery.of(context).size.width * 0.8),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (!isUser && msg['risk_level'] != null)
                      _buildRiskBadge(msg['risk_level']),
                    if (isUser || msg['structured_answer'] == null)
                      Text(msg['content'],
                          style: TextStyle(
                              color: isUser ? Colors.white : Colors.black87,
                              fontSize: 14)),
                    if (!isUser && msg['structured_answer'] != null)
                      const Text("",
                          style:
                              TextStyle(color: Colors.black54, fontSize: 12)),
                  ],
                ),
              ),
            ),
            if (!isUser && msg['safety_notice'] != null)
              _buildSafetyNotice(msg['safety_notice']),
            if (!isUser && msg['structured_answer'] != null)
              _buildStructuredAnswer(
                  Map<String, dynamic>.from(msg['structured_answer'])),
            if (!isUser && msg['danger_symptoms'] != null)
              _buildDangerSymptomCards(msg['danger_symptoms']),
          ],
        );
      },
    );
  }

  // (기타 _buildChatHeader, _buildInputArea, _buildTypingIndicator 등은 이전과 동일하게 사용)

  @override
  Widget build(BuildContext context) {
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
                width: 350,
                height: 500,
                decoration: BoxDecoration(
                    color: Colors.white,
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
            backgroundColor: _isOpen ? Colors.white : AppTheme.primaryBlue,
            child: Icon(_isOpen ? LucideIcons.x : LucideIcons.messageCircle,
                color: _isOpen ? AppTheme.primaryBlue : Colors.white),
          ),
        ),
      ],
    );
  }

  Widget _buildChatHeader() => Container(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 15),
      decoration: const BoxDecoration(
          color: AppTheme.primaryBlue,
          borderRadius: BorderRadius.only(
              topLeft: Radius.circular(25), topRight: Radius.circular(25))),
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
          Text("온라인", style: TextStyle(color: Colors.white70, fontSize: 11))
        ])
      ]));
  Widget _buildTypingIndicator() => Padding(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 8),
      child: Align(
          alignment: Alignment.centerLeft,
          child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              decoration: BoxDecoration(
                  color: AppTheme.backgroundSlate,
                  borderRadius: BorderRadius.circular(15)),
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
      padding: const EdgeInsets.all(16),
      decoration: const BoxDecoration(
          color: Colors.white,
          border: Border(top: BorderSide(color: AppTheme.secondaryBlue))),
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
                        borderSide: BorderSide.none)),
                onSubmitted: (_) => _sendMessage())),
        const SizedBox(width: 10),
        GestureDetector(
            onTap: _sendMessage,
            child: const CircleAvatar(
                backgroundColor: AppTheme.primaryBlue,
                child: Icon(LucideIcons.send, color: Colors.white, size: 20)))
      ]));
}
