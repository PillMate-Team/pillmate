import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';
import 'package:url_launcher/url_launcher.dart';

class HealthReportPage extends StatefulWidget {
  final int userId;
  final String userName;
  final List<Map<String, dynamic>> meds;

  const HealthReportPage({
    super.key,
    required this.userId,
    required this.userName,
    required this.meds,
  });

  @override
  State<HealthReportPage> createState() => _HealthReportPageState();
}

class _HealthReportPageState extends State<HealthReportPage> {
  static const String _baseUrl = 'http://192.168.55.70:8000';

  bool _isLoading = true;
  bool _isOpeningPdf = false;
  Map<String, dynamic>? _report;

  @override
  void initState() {
    super.initState();
    _fetchReport();
  }

  Future<void> _fetchReport() async {
    setState(() => _isLoading = true);
    try {
      final response = await http.get(
        Uri.parse('$_baseUrl/api/reports/ai-context/${widget.userId}'),
      );
      if (response.statusCode != 200) {
        throw Exception(response.body);
      }

      if (!mounted) return;
      setState(() {
        _report =
            jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _isLoading = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('리포트 정보를 불러오지 못했습니다: $e')),
      );
    }
  }

  Future<void> _openPdfReport() async {
    if (_isOpeningPdf) return;
    setState(() => _isOpeningPdf = true);
    final uri = Uri.parse('$_baseUrl/api/reports/pdf/${widget.userId}');

    try {
      final launched = await launchUrl(
        uri,
        mode: LaunchMode.externalApplication,
      );
      if (!launched) {
        throw Exception('PDF 링크를 열 수 없습니다.');
      }
    } catch (e) {
      if (!mounted) return;
      final message = _pdfErrorMessage(e);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(message)),
      );
    } finally {
      if (mounted) setState(() => _isOpeningPdf = false);
    }
  }

  String _pdfErrorMessage(Object error) {
    final rawMessage = error.toString();
    if (rawMessage.contains('Unable to establish connection on channel') ||
        rawMessage.contains('UrlLauncherApi.launchUrl')) {
      return 'PDF 열기 플러그인이 아직 앱에 반영되지 않았습니다. 앱을 완전히 종료한 뒤 다시 빌드해서 실행해주세요.';
    }
    return 'PDF 리포트 생성에 실패했습니다: $error';
  }

  List<Map<String, dynamic>> get _currentMedications {
    final items = _report?['current_medications'];
    if (items is List) {
      return items.whereType<Map<String, dynamic>>().toList();
    }
    return widget.meds
        .map((med) => {
              'name': med['name'],
              'dosage': '-',
              'frequency': med['time'] ?? '-',
              'purpose': '-',
            })
        .toList();
  }

  List<Map<String, dynamic>> get _schedules {
    final items =
        _report?['medication_schedules'] ?? _report?['medication_alarms'];
    if (items is List) {
      return items.whereType<Map<String, dynamic>>().toList();
    }
    return const [];
  }

  Map<String, dynamic> get _adherence {
    final data = _report?['adherence'];
    return data is Map<String, dynamic> ? data : const {};
  }

  Map<String, dynamic> get _profile {
    final data = _report?['user_profile'];
    return data is Map<String, dynamic> ? data : const {};
  }

  List<Map<String, dynamic>> get _warnings {
    final items = _report?['warnings'];
    if (items is List) return items.whereType<Map<String, dynamic>>().toList();
    return const [];
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: AppBar(
        title: const Text("AI 건강 리포트",
            style: TextStyle(color: Colors.black, fontWeight: FontWeight.bold)),
        backgroundColor: Colors.white,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios, color: Colors.black, size: 20),
          onPressed: () => Navigator.pop(context),
        ),
        actions: [
          IconButton(
            onPressed: _fetchReport,
            icon: const Icon(LucideIcons.refreshCw, color: Colors.black87),
          ),
        ],
      ),
      body: _isLoading
          ? const Center(
              child: CircularProgressIndicator(color: AppTheme.primaryBlue),
            )
          : RefreshIndicator(
              onRefresh: _fetchReport,
              color: AppTheme.primaryBlue,
              child: SingleChildScrollView(
                physics: const AlwaysScrollableScrollPhysics(),
                padding: const EdgeInsets.all(20),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _buildSectionTitle("현재 복용 중인 약", LucideIcons.pill),
                    if (_currentMedications.isEmpty)
                      _buildEmptyCard("등록된 약이 없습니다.")
                    else
                      ..._currentMedications.map(_buildMedCard),
                    const SizedBox(height: 32),
                    _buildComplianceSection(),
                    const SizedBox(height: 32),
                    _buildSectionTitle("복용 스케줄", LucideIcons.clock),
                    if (_schedules.isEmpty)
                      _buildEmptyCard("등록된 복용 스케줄이 없습니다.")
                    else
                      ..._schedules.map(_buildScheduleItem),
                    const SizedBox(height: 32),
                    _buildInteractionWarning(),
                    const SizedBox(height: 32),
                    _buildSectionTitle("질환 및 알레르기", LucideIcons.activity),
                    _buildInfoCard(
                        "CHRONIC DISEASES",
                        _profile['chronic_diseases']?.toString() ?? "미입력",
                        Colors.blue),
                    const SizedBox(height: 12),
                    _buildInfoCard(
                        "ALLERGIES",
                        _profile['allergies']?.toString() ?? "미입력",
                        Colors.orange),
                    const SizedBox(height: 40),
                    _buildPdfButton(),
                    const SizedBox(height: 30),
                  ],
                ),
              ),
            ),
    );
  }

  Widget _buildSectionTitle(String title, IconData icon) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Row(
        children: [
          Icon(icon, size: 20, color: AppTheme.primaryBlue),
          const SizedBox(width: 8),
          Text(title,
              style:
                  const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
        ],
      ),
    );
  }

  Widget _buildMedCard(Map<String, dynamic> med) {
    final dosage = med['dosage']?.toString() ?? '-';
    final frequency = med['frequency']?.toString() ?? '-';
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: Colors.grey[200]!),
      ),
      child: Row(
        children: [
          const Icon(LucideIcons.pill, color: AppTheme.primaryBlue),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(med['name']?.toString() ?? "이름 없는 약",
                    style: const TextStyle(
                        fontWeight: FontWeight.bold, fontSize: 15)),
                Text('$dosage · $frequency',
                    style: TextStyle(color: Colors.grey[500], fontSize: 13)),
              ],
            ),
          ),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
            decoration: BoxDecoration(
                color: Colors.green[50],
                borderRadius: BorderRadius.circular(8)),
            child: const Text("ACTIVE",
                style: TextStyle(
                    color: Colors.green,
                    fontSize: 10,
                    fontWeight: FontWeight.bold)),
          ),
        ],
      ),
    );
  }

  Widget _buildComplianceSection() {
    final rate = (_adherence['rate'] as num?)?.toDouble() ?? 0;
    final scheduledCount = _adherence['scheduled_count'] ?? 0;
    final takenCount = _adherence['taken_on_time_count'] ?? 0;
    final missedCount = _adherence['missed_count'] ?? 0;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            _buildSectionTitle("복약 기록 및 순응도", LucideIcons.barChart2),
            Text(
                "${rate.toStringAsFixed(rate.truncateToDouble() == rate ? 0 : 1)}% OVERALL",
                style: const TextStyle(
                    color: AppTheme.primaryBlue,
                    fontWeight: FontWeight.bold,
                    fontSize: 20)),
          ],
        ),
        Container(
          width: double.infinity,
          padding: const EdgeInsets.all(18),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(20),
          ),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceAround,
            children: [
              _buildStat("예정", "$scheduledCount건"),
              _buildStat("복용 완료", "$takenCount건"),
              _buildStat("미복용", "$missedCount건"),
            ],
          ),
        ),
        const SizedBox(height: 10),
        Text(
          _adherence['summary']?.toString() ?? "복약 기록이 아직 없습니다.",
          style: TextStyle(color: Colors.grey[600], height: 1.4),
        ),
      ],
    );
  }

  Widget _buildStat(String label, String value) {
    return Column(
      children: [
        Text(value,
            style: const TextStyle(
                color: AppTheme.primaryBlue,
                fontSize: 18,
                fontWeight: FontWeight.bold)),
        const SizedBox(height: 4),
        Text(label, style: TextStyle(color: Colors.grey[500], fontSize: 12)),
      ],
    );
  }

  Widget _buildScheduleItem(Map<String, dynamic> schedule) {
    final dosage = schedule['dosage']?.toString() ?? '-';
    final frequency = schedule['frequency']?.toString() ?? '-';
    final mealTiming = schedule['meal_timing']?.toString();
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8.0),
      child: Row(
        children: [
          const Icon(Icons.circle, size: 8, color: Colors.blue),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(schedule['drug_name']?.toString() ?? "이름 없는 약",
                    style: const TextStyle(fontWeight: FontWeight.w500)),
                Text(
                  [dosage, frequency, mealTiming]
                      .where((value) => value != null && value != "-")
                      .join(" · "),
                  style: TextStyle(color: Colors.grey[500], fontSize: 12),
                ),
              ],
            ),
          ),
          Text(schedule['intake_time']?.toString() ?? "-",
              style: const TextStyle(
                  color: AppTheme.primaryBlue, fontWeight: FontWeight.bold)),
        ],
      ),
    );
  }

  Widget _buildInteractionWarning() {
    final warning = _warnings.isNotEmpty ? _warnings.first : null;
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.red[50],
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: Colors.red[100]!),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(LucideIcons.alertCircle, color: Colors.red),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(warning?['level']?.toString() ?? "확인 필요",
                    style: const TextStyle(
                        color: Colors.red,
                        fontWeight: FontWeight.bold,
                        fontSize: 16)),
                const SizedBox(height: 4),
                Text(
                  warning?['description']?.toString() ??
                      "등록된 정보 기준으로 별도 주의사항이 없습니다.",
                  style: TextStyle(color: Colors.red[700], fontSize: 13),
                ),
              ],
            ),
          )
        ],
      ),
    );
  }

  Widget _buildInfoCard(String label, String value, Color color) {
    return Row(
      children: [
        Icon(LucideIcons.checkCircle, color: color, size: 16),
        const SizedBox(width: 8),
        Text(label,
            style: TextStyle(
                fontSize: 12,
                color: Colors.grey[400],
                fontWeight: FontWeight.bold)),
        const Spacer(),
        Text(value,
            style: TextStyle(color: color, fontWeight: FontWeight.bold)),
      ],
    );
  }

  Widget _buildEmptyCard(String message) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
      ),
      child: Text(message, style: TextStyle(color: Colors.grey[600])),
    );
  }

  Widget _buildPdfButton() {
    return SizedBox(
      width: double.infinity,
      height: 56,
      child: ElevatedButton.icon(
        onPressed: _isOpeningPdf ? null : _openPdfReport,
        icon: _isOpeningPdf
            ? const SizedBox(
                width: 18,
                height: 18,
                child: CircularProgressIndicator(
                  strokeWidth: 2,
                  color: Colors.white,
                ),
              )
            : const Icon(LucideIcons.fileText, color: Colors.white),
        label: Text(_isOpeningPdf ? "PDF 생성 중..." : "PDF 리포트 생성",
            style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.bold,
                color: Colors.white)),
        style: ElevatedButton.styleFrom(
          backgroundColor: AppTheme.primaryBlue,
          shape:
              RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        ),
      ),
    );
  }
}
