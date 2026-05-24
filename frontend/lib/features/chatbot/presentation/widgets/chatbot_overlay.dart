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

class _ChatBotOverlayState extends State<ChatBotOverlay>
    with SingleTickerProviderStateMixin {
  bool _isOpen = false;
  bool _isTyping = false;
  final TextEditingController _messageController = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  final List<Map<String, String>> _messages = [
    {
      "role": "ai",
      "content": "안녕하세요! PillMate AI 상담사입니다. 복약 방법이나 약물 상호작용에 대해 궁금한 점이 있으신가요?",
    },
  ];

  void _toggleChat() => setState(() => _isOpen = !_isOpen);

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 300),
          curve: Curves.easeOut,
        );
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

    try {
      // 대화 기록을 스키마에 맞게 매핑
      final history = _messages
          .map((m) => {
                "additionalProp1": m['role'] == 'user' ? 'user' : 'ai',
                "additionalProp2": m['content'] ?? "",
                "additionalProp3": DateTime.now().toIso8601String(),
              })
          .toList();

      final response = await http.post(
        Uri.parse('http://10.0.2.2:8001/chat/medication-advice'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          "user_id": widget.userId,
          "session_id": DateTime.now().millisecondsSinceEpoch,
          "message": text,
          "patient_context": {
            // "medications": widget.myMeds,
            // "user_name": widget.userName,
          },
          "conversation_history": history,
          "save_history": false,
          //"include_structured_response": false
        }),
      );

      if (response.statusCode == 200) {
        final Map<String, dynamic> data =
            jsonDecode(utf8.decode(response.bodyBytes));

        // 서버 응답 스키마의 'answer' 필드를 가져오고, 'safety_notice'도 함께 표시
        final String aiAnswer = data['answer'] ?? "답변을 생성할 수 없습니다.";
        final String safetyNotice = data['safety_notice'] ?? "";

        setState(() {
          _messages.add({
            "role": "ai",
            "content": safetyNotice.isNotEmpty
                ? "$aiAnswer\n\n[주의사항]\n$safetyNotice"
                : aiAnswer
          });
          _isTyping = false;
        });
      } else {
        // 서버에서 200이 아닌 응답이 왔을 때의 처리 (에러 발생 시)
        setState(() {
          _messages.add({
            "role": "ai",
            "content": "서버 응답 오류가 발생했습니다. (상태 코드: ${response.statusCode})"
          });
          _isTyping = false;
        });
      }
    } catch (e) {
      setState(() {
        _messages.add({"role": "ai", "content": "죄송합니다. 서버와 연결할 수 없습니다."});
        _isTyping = false;
      });
    }
    _scrollToBottom();
  }

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        // Chat Window Overlay
        if (_isOpen)
          Positioned(
            bottom: 100,
            right: 20,
            child: Material(
              elevation: 20,
              shadowColor: Colors.black26,
              borderRadius: BorderRadius.circular(25),
              child: Container(
                width: MediaQuery.of(context).size.width * 0.85,
                height: MediaQuery.of(context).size.height * 0.6,
                constraints: const BoxConstraints(
                  maxWidth: 400,
                  maxHeight: 600,
                ),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(25),
                  border: Border.all(color: AppTheme.secondaryBlue, width: 1),
                ),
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

        // Floating Toggle Button
        Positioned(
          bottom: 30,
          right:
              20, // Positioned on the left to avoid overlap with FAB on the right
          child: FloatingActionButton(
            onPressed: _toggleChat,
            backgroundColor: _isOpen ? Colors.white : AppTheme.primaryBlue,
            elevation: 10,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(20),
            ),
            child: Icon(
              _isOpen ? LucideIcons.x : LucideIcons.messageCircle,
              color: _isOpen ? AppTheme.primaryBlue : Colors.white,
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildChatHeader() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 15),
      decoration: const BoxDecoration(
        color: AppTheme.primaryBlue,
        borderRadius: BorderRadius.only(
          topLeft: Radius.circular(25),
          topRight: Radius.circular(25),
        ),
      ),
      child: Row(
        children: [
          const CircleAvatar(
            backgroundColor: Colors.white24,
            child: Icon(LucideIcons.bot, color: Colors.white, size: 20),
          ),
          const SizedBox(width: 12),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                "PillMate AI 상담사",
                style: TextStyle(
                  color: Colors.white,
                  fontWeight: FontWeight.bold,
                  fontSize: 16,
                ),
              ),
              const Text(
                "온라인",
                style: TextStyle(color: Colors.white70, fontSize: 11),
              ),
            ],
          ),
        ],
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
        return Align(
          alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
          child: Container(
            margin: const EdgeInsets.only(bottom: 12),
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            decoration: BoxDecoration(
              color: isUser ? AppTheme.primaryBlue : AppTheme.backgroundSlate,
              borderRadius: BorderRadius.only(
                topLeft: const Radius.circular(18),
                topRight: const Radius.circular(18),
                bottomLeft: Radius.circular(isUser ? 18 : 0),
                bottomRight: Radius.circular(isUser ? 0 : 18),
              ),
            ),
            constraints: BoxConstraints(
              maxWidth: MediaQuery.of(context).size.width * 0.65,
            ),
            child: Text(
              msg['content']!,
              style: TextStyle(
                color: isUser ? Colors.white : Colors.black87,
                fontSize: 14,
                height: 1.4,
              ),
            ),
          ),
        );
      },
    );
  }

  Widget _buildTypingIndicator() {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 8),
      child: Align(
        alignment: Alignment.centerLeft,
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: AppTheme.backgroundSlate,
            borderRadius: BorderRadius.circular(15),
          ),
          child: const Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              SizedBox(
                width: 12,
                height: 12,
                child: CircularProgressIndicator(
                  strokeWidth: 2,
                  color: AppTheme.primaryBlue,
                ),
              ),
              SizedBox(width: 8),
              Text(
                "AI가 생각 중입니다...",
                style: TextStyle(fontSize: 12, color: Colors.grey),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildInputArea() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: const BoxDecoration(
        color: Colors.white,
        border: Border(top: BorderSide(color: AppTheme.secondaryBlue)),
      ),
      child: Row(
        children: [
          Expanded(
            child: TextField(
              controller: _messageController,
              decoration: InputDecoration(
                hintText: "궁금한 것을 물어보세요...",
                hintStyle: const TextStyle(fontSize: 14),
                filled: true,
                fillColor: AppTheme.backgroundSlate,
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(25),
                  borderSide: BorderSide.none,
                ),
                contentPadding: const EdgeInsets.symmetric(
                  horizontal: 20,
                  vertical: 10,
                ),
              ),
              onSubmitted: (_) => _sendMessage(),
            ),
          ),
          const SizedBox(width: 10),
          GestureDetector(
            onTap: _sendMessage,
            child: Container(
              padding: const EdgeInsets.all(12),
              decoration: const BoxDecoration(
                color: AppTheme.primaryBlue,
                shape: BoxShape.circle,
              ),
              child: const Icon(
                LucideIcons.send,
                color: Colors.white,
                size: 20,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
