import 'package:flutter/material.dart';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';

class HealthReportPage extends StatelessWidget {
  final String userName;
  final List<Map<String, dynamic>> meds;

  const HealthReportPage({
    super.key,
    required this.userName,
    required this.meds,
  });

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
          TextButton(
            onPressed: () {},
            child: const Text("CLINICAL VIEW",
                style: TextStyle(
                    color: AppTheme.primaryBlue, fontWeight: FontWeight.bold)),
          )
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // 1. 현재 복용 중인 약
            _buildSectionTitle("현재 복용 중인 약", LucideIcons.pill),
            ...meds
                .map((med) => _buildMedCard(med['name'], med['time'], true))
                .toList(),

            const SizedBox(height: 32),

            // 2. 복용 기록 및 순응도
            _buildComplianceSection(),

            const SizedBox(height: 32),

            // 3. 복용 스케줄
            _buildSectionTitle("복용 스케줄", LucideIcons.clock),
            _buildScheduleItem("타이레놀정", "09:00 AM"),
            _buildScheduleItem("슈카민정", "09:00 AM"),

            const SizedBox(height: 32),

            // 4. 상호작용 위험 정보 (경고창)
            _buildInteractionWarning(),

            const SizedBox(height: 32),

            // 5. 질환 및 알레르기
            _buildSectionTitle("질환 및 알레르기", LucideIcons.activity),
            _buildInfoCard("CHRONIC DISEASES", "고혈압", Colors.blue),
            const SizedBox(height: 12),
            _buildInfoCard("ALLERGIES", "꽃가루", Colors.orange),

            const SizedBox(height: 40),

            // 6. PDF 리포트 생성 버튼
            SizedBox(
              width: double.infinity,
              height: 56,
              child: ElevatedButton.icon(
                onPressed: () {},
                icon: const Icon(LucideIcons.fileText, color: Colors.white),
                label: const Text("PDF 리포트 생성",
                    style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.bold,
                        color: Colors.white)),
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.primaryBlue,
                  shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(16)),
                ),
              ),
            ),
            const SizedBox(height: 30),
          ],
        ),
      ),
    );
  }

  // 공통 섹션 타이틀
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

  // 약 카드 위젯
  Widget _buildMedCard(String name, String info, bool isActive) {
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: Colors.grey[200]!)),
      child: Row(
        children: [
          const Icon(LucideIcons.pill, color: AppTheme.primaryBlue),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(name,
                    style: const TextStyle(
                        fontWeight: FontWeight.bold, fontSize: 15)),
                Text(info,
                    style: TextStyle(color: Colors.grey[500], fontSize: 13)),
              ],
            ),
          ),
          if (isActive)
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

  // 복용 순응도 섹션 (차트 포함)
  Widget _buildComplianceSection() {
    return Column(
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            _buildSectionTitle("복약 기록 및 순응도", LucideIcons.barChart2),
            const Text("0% OVERALL",
                style: TextStyle(
                    color: AppTheme.primaryBlue,
                    fontWeight: FontWeight.bold,
                    fontSize: 20)),
          ],
        ),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
              .map((day) => Column(
                    children: [
                      Container(
                          height: 80,
                          width: 35,
                          decoration: BoxDecoration(
                              color: Colors.blue[50],
                              borderRadius: BorderRadius.circular(8))),
                      const SizedBox(height: 8),
                      Text(day,
                          style:
                              TextStyle(fontSize: 10, color: Colors.grey[400])),
                    ],
                  ))
              .toList(),
        ),
      ],
    );
  }

  // 스케줄 아이템
  Widget _buildScheduleItem(String name, String time) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8.0),
      child: Row(
        children: [
          const Icon(Icons.circle, size: 8, color: Colors.blue),
          const SizedBox(width: 12),
          Text(name, style: const TextStyle(fontWeight: FontWeight.w500)),
          const Spacer(),
          Text(time,
              style: const TextStyle(
                  color: AppTheme.primaryBlue, fontWeight: FontWeight.bold)),
        ],
      ),
    );
  }

  // 상호작용 위험 경고창
  Widget _buildInteractionWarning() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
          color: Colors.red[50],
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: Colors.red[100]!)),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(LucideIcons.alertCircle, color: Colors.red),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text("주의가 필요한 조합입니다",
                    style: TextStyle(
                        color: Colors.red,
                        fontWeight: FontWeight.bold,
                        fontSize: 16)),
                const SizedBox(height: 4),
                Text("혈압약과 특정 영양제 사이의 상호작용이 감지되었습니다. 의사와 상담하십시오.",
                    style: TextStyle(color: Colors.red[700], fontSize: 13)),
              ],
            ),
          )
        ],
      ),
    );
  }

  // 질환/알레르기 카드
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
}
