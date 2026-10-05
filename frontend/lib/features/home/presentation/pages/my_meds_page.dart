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

// 서버 risk_level별 컬러 코딩: 안전=파랑, 주의=주황, 위험=빨강
class _RiskStyle {
  final String label;
  final Color color;
  final Color background;
  final Color border;
  final IconData icon;

  const _RiskStyle(
      this.label, this.color, this.background, this.border, this.icon);

  static _RiskStyle of(String? riskLevel) {
    switch (riskLevel) {
      case 'safe':
        return const _RiskStyle('안전', Color(0xFF2563EB), Color(0xFFEFF6FF),
            Color(0xFFBFDBFE), LucideIcons.checkCircle2);
      case 'caution':
        return const _RiskStyle('주의', Color(0xFFEA580C), Color(0xFFFFF7ED),
            Color(0xFFFED7AA), LucideIcons.alertCircle);
      case 'risk':
        return const _RiskStyle('위험', Color(0xFFDC2626), Color(0xFFFEF2F2),
            Color(0xFFFECACA), LucideIcons.alertTriangle);
      default:
        return const _RiskStyle('확인 불가', Color(0xFF64748B), Color(0xFFF8FAFC),
            Color(0xFFE2E8F0), LucideIcons.helpCircle);
    }
  }
}

class _MyMedsPageState extends State<MyMedsPage> {
  List<dynamic> myMeds = [];
  String? aiReport;
  String? riskLevel;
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
      if (medsResponse.statusCode != 200) {
        _finish(report: "복용 중인 약 목록을 불러오지 못했습니다.");
        return;
      }

      final List<dynamic> meds =
          jsonDecode(utf8.decode(medsResponse.bodyBytes));
      final drugNames =
          meds.map((m) => m['medication']['drug_name'] as String).toList();
      if (mounted) setState(() => myMeds = meds);

      if (drugNames.length < 2) {
        _finish(report: "약이 2개 이상 등록되면 상호작용을 분석해 드립니다.");
        return;
      }

      final interactUrl = Uri.parse('http://192.168.55.70:8001/interactions');
      final interactResponse = await http.post(
        interactUrl,
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({"drug_names": drugNames}),
      );
      final data = jsonDecode(utf8.decode(interactResponse.bodyBytes));

      if (interactResponse.statusCode == 200) {
        _finish(
          report: data['ai_report']?.toString(),
          risk: data['risk_level']?.toString(),
        );
      } else {
        _finish(
            report: "상호작용 분석에 실패했습니다.\n${data['detail'] ?? ''}".trim());
      }
    } catch (e) {
      _finish(report: "상호작용 분석 중 오류가 발생했습니다.");
    }
  }

  void _finish({String? report, String? risk}) {
    if (!mounted) return;
    setState(() {
      aiReport = report;
      riskLevel = risk;
      _isLoading = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    final style = _RiskStyle.of(riskLevel);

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
                    width: double.infinity,
                    padding: const EdgeInsets.all(20),
                    decoration: BoxDecoration(
                      color: style.background,
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(color: style.border),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        if (riskLevel != null) ...[
                          Row(
                            children: [
                              Icon(style.icon, color: style.color, size: 20),
                              const SizedBox(width: 8),
                              Container(
                                padding: const EdgeInsets.symmetric(
                                    horizontal: 10, vertical: 4),
                                decoration: BoxDecoration(
                                  color: style.color,
                                  borderRadius: BorderRadius.circular(8),
                                ),
                                child: Text(style.label,
                                    style: const TextStyle(
                                        color: Colors.white,
                                        fontSize: 12,
                                        fontWeight: FontWeight.bold)),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),
                        ],
                        Text(aiReport ?? "분석된 내용이 없습니다.",
                            style: TextStyle(
                                fontSize: 14,
                                height: 1.5,
                                color: riskLevel == null
                                    ? Colors.grey[700]
                                    : Colors.black87)),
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
          Expanded(
            child: Text(drugName,
                style: const TextStyle(fontWeight: FontWeight.w600),
                maxLines: 2,
                overflow: TextOverflow.ellipsis),
          ),
          const SizedBox(width: 8),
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
