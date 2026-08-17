import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';
import 'package:lucide_icons/lucide_icons.dart';

class MyMedsPage extends StatefulWidget {
  final int userId;
  const MyMedsPage({super.key, required this.userId});

  @override
  State<MyMedsPage> createState() => _MyMedsPageState();
}

class _MyMedsPageState extends State<MyMedsPage> {
  List<dynamic> myMeds = [];
  String? aiReport;
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _fetchMyMedsAndAnalyze();
  }

  Future<void> _fetchMyMedsAndAnalyze() async {
    try {
      final medsUrl =
          Uri.parse('http://192.168.55.70:8000/users/${widget.userId}/medications');
      final medsResponse = await http.get(medsUrl);

      if (medsResponse.statusCode == 200) {
        final List<dynamic> meds =
            jsonDecode(utf8.decode(medsResponse.bodyBytes));
        List<String> drugNames =
            meds.map((m) => m['medication']['drug_name'] as String).toList();

        setState(() => myMeds = meds);

        final interactUrl = Uri.parse('http://192.168.55.70:8001/interactions');
        final interactResponse = await http.post(
          interactUrl,
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({"drug_names": drugNames}),
        );

        if (interactResponse.statusCode == 200) {
          final data = jsonDecode(utf8.decode(interactResponse.bodyBytes));
          setState(() {
            aiReport = data['ai_report'];
            _isLoading = false;
          });
        }
      }
    } catch (e) {
      setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    // 분석 결과가 주의/위험인지 확인하여 색상 분기 처리
    bool isWarning = aiReport != null &&
        (aiReport!.contains("주의") || aiReport!.contains("위험"));

    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: AppBar(
        title: const Text("상호작용 체크",
            style: TextStyle(fontWeight: FontWeight.bold)),
        backgroundColor: Colors.white,
        elevation: 0,
        foregroundColor: Colors.black,
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text("복용 중인 약물",
                      style:
                          TextStyle(fontWeight: FontWeight.bold, fontSize: 18)),
                  const SizedBox(height: 12),
                  // 약물 카드 리스트
                  ...myMeds
                      .map((m) => _buildMedCard(m['medication']['drug_name'])),
                  const SizedBox(height: 30),
                  const Text("분석 결과",
                      style:
                          TextStyle(fontWeight: FontWeight.bold, fontSize: 18)),
                  const SizedBox(height: 12),
                  // 결과 카드 레이아웃
                  Container(
                    padding: const EdgeInsets.all(20),
                    decoration: BoxDecoration(
                      color: isWarning
                          ? const Color(0xFFFFF1F1)
                          : const Color(0xFFF0F9FF),
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(
                          color: isWarning
                              ? Colors.red.shade100
                              : Colors.blue.shade100),
                    ),
                    child: Row(
                      children: [
                        Icon(
                            isWarning
                                ? LucideIcons.alertTriangle
                                : LucideIcons.checkCircle2,
                            color: isWarning ? Colors.red : Colors.blue),
                        const SizedBox(width: 15),
                        Expanded(
                            child: Text(aiReport ?? "분석된 내용이 없습니다.",
                                style: const TextStyle(
                                    fontSize: 14, height: 1.5))),
                      ],
                    ),
                  ),
                ],
              ),
            ),
    );
  }

  Widget _buildMedCard(String drugName) {
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
      decoration: BoxDecoration(
          color: Colors.white, borderRadius: BorderRadius.circular(12)),
      child: Row(
        children: [
          const Icon(LucideIcons.pill, color: Colors.blue),
          const SizedBox(width: 12),
          Text(drugName, style: const TextStyle(fontWeight: FontWeight.w600)),
          const Spacer(),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
            decoration: BoxDecoration(
                color: const Color(0xFFF1F5F9),
                borderRadius: BorderRadius.circular(6)),
            child: const Text("ACTIVE",
                style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold)),
          ),
        ],
      ),
    );
  }
}
