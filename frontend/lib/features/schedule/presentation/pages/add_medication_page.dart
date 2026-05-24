import 'package:flutter/material.dart';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';
import 'dart:convert';
import 'package:http/http.dart' as http;

class AddMedicationPage extends StatefulWidget {
  final int userId;

  const AddMedicationPage({super.key, required this.userId});

  @override
  State<AddMedicationPage> createState() => _AddMedicationPageState();
}

class _AddMedicationPageState extends State<AddMedicationPage> {
  final TextEditingController _nameController = TextEditingController();
  final TextEditingController _dosageController = TextEditingController();
  String _selectedUnit = '정';
  String _selectedFrequency = '매일';
  TimeOfDay _selectedTime = const TimeOfDay(hour: 8, minute: 0);

  // 검색 결과를 저장할 변수
  Map<String, dynamic>? _selectedDrug;

  String _timeOfDayFor(TimeOfDay time) {
    final hour = time.hour;
    if (hour >= 5 && hour < 11) return 'morning';
    if (hour >= 11 && hour < 16) return 'afternoon';
    if (hour >= 16 && hour < 21) return 'evening';
    return 'night';
  }

  // 약 검색 함수 (기존 UI를 건드리지 않고 로직만 추가)
  Future<void> _searchDrug() async {
    final name = _nameController.text;
    if (name.isEmpty) return;

    try {
      final response = await http.get(Uri.parse(
          'http://10.0.2.2:8000/medications/search/drug?item_name=$name'));
      if (response.statusCode == 200) {
        final List<dynamic> results = json.decode(response.body);
        if (results.isNotEmpty) {
          final firstResult = results.first as Map<String, dynamic>;
          final normalizedDrug = {
            'item_seq': firstResult['itemSeq']?.toString() ??
                firstResult['item_seq']?.toString(),
            'drug_name': firstResult['itemName']?.toString() ??
                firstResult['item_name']?.toString(),
            'manufacturer': firstResult['entpName']?.toString() ??
                firstResult['manufacturer']?.toString(),
            'efficacy': firstResult['efcyQesitm']?.toString() ??
                firstResult['efficacy']?.toString(),
            'warning': firstResult['atpnQesitm']?.toString() ??
                firstResult['warning']?.toString(),
          };

          setState(() {
            _selectedDrug = normalizedDrug;
            _nameController.text =
                normalizedDrug['drug_name'] ?? _nameController.text;
          });
        } else {
          ScaffoldMessenger.of(context)
              .showSnackBar(const SnackBar(content: Text('검색 결과가 없습니다.')));
        }
      } else if (response.statusCode == 422) {
        debugPrint("422 상세 에러: ${response.body}");
        // 이 로그를 보면 "name field required"인지, "invalid type"인지 명확히 나옵니다.
      } else {
        debugPrint("기타 에러: ${response.statusCode} - ${response.body}");
      }
    } catch (e) {
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text('검색 실패: $e')));
    }
  }

  Future<void> _registerMedication() async {
    // 1. 선택된 약 데이터가 있는지 확인 (하드코딩 방지)
    if (_selectedDrug == null) {
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('약을 먼저 검색하고 선택해주세요.')));
      return;
    }

    try {
      // 2. 실제 검색된 약 데이터를 사용
      final medResponse = await http.post(
        Uri.parse(
            'http://10.0.2.2:8000/users/${widget.userId}/medications/from-external'),
        headers: {"Content-Type": "application/json"},
        body: json.encode({
          "item_seq": _selectedDrug!['item_seq']?.toString() ?? '',
          "dosage":
              _dosageController.text.isEmpty ? '1정' : _dosageController.text,
          "frequency": _selectedFrequency,
          "drug_name": _selectedDrug!['drug_name']?.toString() ?? '',
          "manufacturer":
              _selectedDrug!['manufacturer']?.toString() ?? '제조사 정보 없음',
          "efficacy": _selectedDrug!['efficacy']?.toString() ?? '효능 정보 없음',
          "warning": _selectedDrug!['warning']?.toString() ?? '주의사항 정보 없음',
        }),
      );

      if (medResponse.statusCode != 200 && medResponse.statusCode != 201) {
        throw Exception('약 등록 실패: ${medResponse.body}');
      }

      final medData = json.decode(medResponse.body) as Map<String, dynamic>;
      final medId = medData['user_medication_id'] ?? medData['id'];

      if (medId == null) {
        throw Exception('약 등록 응답에 user_medication_id가 없습니다: $medData');
      }

      final String formattedTime =
          "${_selectedTime.hour.toString().padLeft(2, '0')}:${_selectedTime.minute.toString().padLeft(2, '0')}:00";
      final String timeOfDay = _timeOfDayFor(_selectedTime);

      final scheduleResponse = await http.post(
        Uri.parse(
            'http://10.0.2.2:8000/users/${widget.userId}/medication-schedules'),
        headers: {"Content-Type": "application/json"},
        body: json.encode({
          "user_medication_id": medId,
          "time_of_day": timeOfDay,
          "scheduled_time": formattedTime,
          "meal_timing": "식후",
          "enabled": true
        }),
      );

      if (scheduleResponse.statusCode == 200 ||
          scheduleResponse.statusCode == 201) {
        if (mounted) Navigator.pop(context, true);
      } else {
        throw Exception('스케줄 등록 실패: ${scheduleResponse.body}');
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text('오류 발생: $e')));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        leading: IconButton(
          icon: const Icon(Icons.close, color: Colors.black),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text("약 등록하기",
            style: TextStyle(color: Colors.black, fontWeight: FontWeight.bold)),
        centerTitle: true,
        backgroundColor: Colors.white,
        elevation: 0,
      ),
      body: Padding(
        padding: const EdgeInsets.all(20.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _buildBasicInfoSection(),
            const SizedBox(height: 24),
            _buildFrequencySection(),
            const SizedBox(height: 24),
            _buildTimeSection(),
            const Spacer(),
            _buildSubmitButton(),
          ],
        ),
      ),
    );
  }

  Widget _buildBasicInfoSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text("기본 정보",
            style: TextStyle(fontWeight: FontWeight.bold, color: Colors.grey)),
        const SizedBox(height: 10),
        // 이름 입력창 끝에 검색 버튼을 추가했습니다.
        Row(
          children: [
            Expanded(
              child: TextField(
                controller: _nameController,
                decoration: InputDecoration(
                  hintText: "약 이름을 입력하세요",
                  filled: true,
                  fillColor: Colors.grey[100],
                  border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(12),
                      borderSide: BorderSide.none),
                ),
              ),
            ),
            const SizedBox(width: 8),
            IconButton(
              icon: const Icon(Icons.search, color: AppTheme.primaryBlue),
              onPressed: _searchDrug, // 검색 함수 연결
            ),
          ],
        ),
        const SizedBox(height: 10),
        Row(
          children: [
            Expanded(
              child: TextField(
                controller: _dosageController,
                keyboardType: TextInputType.number,
                decoration: InputDecoration(
                  hintText: "복용량",
                  filled: true,
                  fillColor: Colors.grey[100],
                  border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(12),
                      borderSide: BorderSide.none),
                ),
              ),
            ),
            const SizedBox(width: 10),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12),
              decoration: BoxDecoration(
                  color: Colors.grey[100],
                  borderRadius: BorderRadius.circular(12)),
              child: DropdownButton<String>(
                value: _selectedUnit,
                underline: const SizedBox(),
                items: ['정', '포', 'ml']
                    .map((e) => DropdownMenuItem(value: e, child: Text(e)))
                    .toList(),
                onChanged: (val) => setState(() => _selectedUnit = val!),
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildFrequencySection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text("복용 빈도",
            style: TextStyle(fontWeight: FontWeight.bold, color: Colors.grey)),
        const SizedBox(height: 10),
        Row(
          children: ['매일', '특정 요일', '간격'].map((f) {
            final isSelected = _selectedFrequency == f;
            return Expanded(
              child: GestureDetector(
                onTap: () => setState(() => _selectedFrequency = f),
                child: Container(
                  margin: const EdgeInsets.symmetric(horizontal: 4),
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  decoration: BoxDecoration(
                    color: isSelected ? AppTheme.primaryBlue : Colors.grey[100],
                    borderRadius: BorderRadius.circular(12),
                  ),
                  alignment: Alignment.center,
                  child: Text(f,
                      style: TextStyle(
                          color: isSelected ? Colors.white : Colors.black,
                          fontWeight: FontWeight.bold)),
                ),
              ),
            );
          }).toList(),
        ),
      ],
    );
  }

  Widget _buildTimeSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text("알림 시간",
            style: TextStyle(fontWeight: FontWeight.bold, color: Colors.grey)),
        const SizedBox(height: 10),
        InkWell(
          onTap: () async {
            final picked = await showTimePicker(
                context: context, initialTime: _selectedTime);
            if (picked != null) setState(() => _selectedTime = picked);
          },
          child: Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
                color: Colors.grey[100],
                borderRadius: BorderRadius.circular(12)),
            child: Row(
              children: [
                const Icon(LucideIcons.clock, color: AppTheme.primaryBlue),
                const SizedBox(width: 10),
                Text(_selectedTime.format(context),
                    style: const TextStyle(
                        fontSize: 16, fontWeight: FontWeight.bold)),
                const Spacer(),
                const Icon(Icons.chevron_right, color: Colors.grey),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildSubmitButton() {
    return SizedBox(
      width: double.infinity,
      height: 50,
      child: ElevatedButton(
        style: ElevatedButton.styleFrom(
            backgroundColor: AppTheme.primaryBlue,
            shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12))),
        onPressed: _registerMedication, // 함수 연결
        child: const Text("등록 완료",
            style: TextStyle(
                color: Colors.white,
                fontWeight: FontWeight.bold,
                fontSize: 16)),
      ),
    );
  }
}
