import 'dart:io';
import 'dart:convert';

import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';

class CameraScreen extends StatefulWidget {
  final int userId;

  const CameraScreen({super.key, required this.userId});

  @override
  State<CameraScreen> createState() => _CameraScreenState();
}

class _CameraScreenState extends State<CameraScreen> {
  CameraController? _controller;
  Future<void>? _initializeControllerFuture;
  bool _isInitializing = true;
  bool _isProcessing = false;
  bool _isRegistering = false;
  String? _error;
  String? _capturedImagePath;
  String? _extractedText;
  String? _interactionMessage;
  String? _riskLevel;
  List<Map<String, dynamic>> _candidates = [];
  final Set<String> _selectedItemSeqs = {};

  @override
  void initState() {
    super.initState();
    _initCamera();
  }

  Future<void> _initCamera() async {
    try {
      final cameras = await availableCameras();
      if (cameras.isEmpty) {
        setState(() {
          _error = "사용 가능한 카메라가 없습니다.";
          _isInitializing = false;
        });
        return;
      }

      _controller = CameraController(
        cameras.first,
        ResolutionPreset.high,
        enableAudio: false,
      );

      _initializeControllerFuture = _controller!.initialize();
      await _initializeControllerFuture;

      if (mounted) {
        setState(() {
          _isInitializing = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = _cameraErrorMessage(e);
          _isInitializing = false;
        });
      }
    }
  }

  String _cameraErrorMessage(Object error) {
    final rawMessage = error.toString();
    if (rawMessage.contains('Unable to establish connection on channel') ||
        rawMessage.contains('CameraApi.getAvailableCameras')) {
      return '카메라 플러그인이 아직 앱에 반영되지 않았습니다.\n앱을 완전히 종료한 뒤 다시 빌드해서 실행해주세요.';
    }

    if (error is CameraException) {
      return _handleCameraError(error);
    }

    return '카메라 초기화 중 오류가 발생했습니다.';
  }

  String _handleCameraError(CameraException e) {
    switch (e.code) {
      case 'CameraAccessDenied':
        return '카메라 접근 권한이 거부되었습니다.';
      case 'CameraAccessDeniedWithoutPrompt':
        return '설정에서 카메라 권한을 허용해주세요.';
      case 'CameraAccessRestricted':
        return '카메라 접근이 제한되었습니다.';
      default:
        return e.description ?? '알 수 없는 카메라 오류가 발생했습니다.';
    }
  }

  @override
  void dispose() {
    _controller?.dispose();
    super.dispose();
  }

  Future<void> _takePicture() async {
    if (_controller == null ||
        !_controller!.value.isInitialized ||
        _isProcessing) {
      return;
    }

    try {
      final image = await _controller!.takePicture();

      if (!mounted) return;
      setState(() {
        _capturedImagePath = image.path;
        _candidates = [];
        _selectedItemSeqs.clear();
        _extractedText = null;
        _interactionMessage = null;
        _riskLevel = null;
      });
      await _analyzeImage(image.path);
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('사진 촬영 중 오류가 발생했습니다: $e')),
      );
    }
  }

  Future<void> _analyzeImage(String imagePath) async {
    setState(() {
      _isProcessing = true;
      _error = null;
    });

    try {
      final request = http.MultipartRequest(
        'POST',
        Uri.parse('http://192.168.55.70:8001/ocr/candidates/image'),
      )
        ..fields['limit_per_drug'] = '5'
        ..files.add(await http.MultipartFile.fromPath('file', imagePath));

      final streamedResponse = await request.send();
      final response = await http.Response.fromStream(streamedResponse);
      final decodedBody = utf8.decode(response.bodyBytes);

      if (response.statusCode != 200) {
        throw Exception(decodedBody);
      }

      final data = jsonDecode(decodedBody) as Map<String, dynamic>;
      final candidates = (data['candidates'] as List<dynamic>? ?? [])
          .whereType<Map<String, dynamic>>()
          .toList();

      final selected = <String>{};
      final seenSources = <String>{};
      for (final candidate in candidates) {
        final source = candidate['source_drug_name']?.toString() ??
            candidate['drug_name']?.toString() ??
            '';
        final itemSeq = candidate['item_seq']?.toString();
        if (itemSeq != null && itemSeq.isNotEmpty && seenSources.add(source)) {
          selected.add(itemSeq);
        }
      }

      if (!mounted) return;
      setState(() {
        _extractedText = data['extracted_text']?.toString();
        _candidates = candidates;
        _selectedItemSeqs
          ..clear()
          ..addAll(selected);
        _isProcessing = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'OCR 분석에 실패했습니다. 처방봉투를 밝은 곳에서 다시 촬영해주세요.';
        _isProcessing = false;
      });
    }
  }

  Future<void> _registerSelectedMedications() async {
    final selected = _selectedCandidates;
    if (selected.isEmpty || _isRegistering) return;

    setState(() => _isRegistering = true);
    final medications = selected.map((candidate) {
      final frequencyPerDay = int.tryParse(
              candidate['frequency_per_day']?.toString() ?? '') ??
          1;
      return {
        'item_seq': candidate['item_seq']?.toString() ?? '',
        'drug_name': candidate['drug_name']?.toString() ?? '이름 없음',
        'manufacturer': candidate['manufacturer']?.toString(),
        'efficacy': candidate['efficacy']?.toString(),
        'warning': candidate['warning']?.toString(),
        'dosage': '1정',
        'frequency': '하루 $frequencyPerDay회',
        'frequency_per_day': frequencyPerDay,
        'end_date': candidate['end_date']?.toString(),
      };
    }).toList();

    try {
      final interactionResponse = await http.post(
        Uri.parse('http://192.168.55.70:8001/ocr/interaction-check'),
        headers: {'Content-Type': 'application/json'},
        body:
            jsonEncode({'user_id': widget.userId, 'medications': medications}),
      );

      final interactionBody = utf8.decode(interactionResponse.bodyBytes);
      if (interactionResponse.statusCode != 200) {
        throw Exception(interactionBody);
      }
      final interactionData =
          jsonDecode(interactionBody) as Map<String, dynamic>;

      if (!mounted) return;
      setState(() {
        _interactionMessage = interactionData['ai_report']?.toString() ??
            interactionData['message']?.toString();
        _riskLevel = interactionData['risk_level']?.toString();
      });

      final shouldRegister = await _confirmRegistration(interactionData);
      if (shouldRegister != true) {
        if (mounted) setState(() => _isRegistering = false);
        return;
      }

      final registerResponse = await http.post(
        Uri.parse('http://192.168.55.70:8001/ocr/register-selection'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'user_id': widget.userId,
          'medications': medications,
          'interaction_confirmed': true,
        }),
      );

      final registerBody = utf8.decode(registerResponse.bodyBytes);
      if (registerResponse.statusCode != 200) {
        throw Exception(registerBody);
      }

      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('선택한 약을 등록했습니다.'),
          backgroundColor: AppTheme.primaryBlue,
        ),
      );
      Navigator.pop(context, true);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('등록에 실패했습니다: $e')),
        );
      }
    } finally {
      if (mounted) setState(() => _isRegistering = false);
    }
  }

  Future<bool?> _confirmRegistration(Map<String, dynamic> interactionData) {
    final riskLevel = interactionData['risk_level']?.toString() ?? 'unknown';
    final message = interactionData['ai_report']?.toString() ??
        interactionData['message']?.toString() ??
        '상호작용 확인이 완료되었습니다.';
    final isRisk = riskLevel == 'risk';

    return showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(isRisk ? '주의가 필요한 조합입니다' : '상호작용 확인'),
        content: SingleChildScrollView(child: Text(message)),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('취소'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: Text(isRisk ? '확인 후 등록' : '등록'),
          ),
        ],
      ),
    );
  }

  List<Map<String, dynamic>> get _selectedCandidates {
    return _candidates
        .where((candidate) =>
            _selectedItemSeqs.contains(candidate['item_seq']?.toString()))
        .toList();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      body: _isInitializing
          ? const Center(child: CircularProgressIndicator(color: Colors.white))
          : _error != null
              ? _buildErrorState()
              : _capturedImagePath != null
                  ? _buildOcrReview()
                  : _buildCameraPreview(),
    );
  }

  Widget _buildErrorState() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const Icon(Icons.error_outline, color: Colors.white, size: 64),
          const SizedBox(height: 16),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 32),
            child: Text(
              _error!,
              textAlign: TextAlign.center,
              style: const TextStyle(color: Colors.white, fontSize: 16),
            ),
          ),
          const SizedBox(height: 24),
          ElevatedButton(
            onPressed: () {
              setState(() {
                _isInitializing = true;
                _error = null;
                _capturedImagePath = null;
              });
              _initCamera();
            },
            child: const Text("다시 시도"),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text("뒤로 가기", style: TextStyle(color: Colors.white70)),
          ),
        ],
      ),
    );
  }

  Widget _buildCameraPreview() {
    return Stack(
      children: [
        Positioned.fill(
          child: CameraPreview(_controller!),
        ),
        Positioned.fill(
          child: Container(color: Colors.black.withValues(alpha: 0.18)),
        ),
        Positioned(
          top: 44,
          left: 16,
          child: IconButton(
            icon: const Icon(Icons.close, color: Colors.white, size: 28),
            onPressed: () => Navigator.pop(context),
          ),
        ),
        const Positioned(
          top: 54,
          left: 64,
          right: 24,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                '처방봉투 스캔',
                style: TextStyle(
                  color: Colors.white,
                  fontSize: 22,
                  fontWeight: FontWeight.bold,
                ),
              ),
              SizedBox(height: 6),
              Text(
                '약 이름과 복용 정보가 보이도록 봉투를 프레임 안에 맞춰주세요.',
                style: TextStyle(color: Colors.white70, fontSize: 13),
              ),
            ],
          ),
        ),
        Center(
          child: Container(
            width: MediaQuery.of(context).size.width - 48,
            height: 360,
            decoration: BoxDecoration(
              border: Border.all(color: Colors.white, width: 2),
              borderRadius: BorderRadius.circular(18),
            ),
            child: Stack(
              children: [
                Positioned(
                  top: 16,
                  left: 16,
                  child: Icon(LucideIcons.scanLine,
                      color: Colors.white.withValues(alpha: 0.9), size: 26),
                ),
                const Align(
                  alignment: Alignment.bottomCenter,
                  child: Padding(
                    padding: EdgeInsets.only(bottom: 18),
                    child: Text(
                      '처방봉투 전체가 선명하게 보이면 촬영하세요',
                      style: TextStyle(
                        color: Colors.white,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
        Align(
          alignment: Alignment.bottomCenter,
          child: Padding(
            padding: const EdgeInsets.only(bottom: 46),
            child: GestureDetector(
              onTap: _takePicture,
              child: Container(
                height: 80,
                width: 80,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  border: Border.all(color: Colors.white, width: 5),
                ),
                child: Center(
                  child: Container(
                    height: 60,
                    width: 60,
                    decoration: const BoxDecoration(
                      color: Colors.white,
                      shape: BoxShape.circle,
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildOcrReview() {
    return Scaffold(
      backgroundColor: AppTheme.backgroundSlate,
      appBar: AppBar(
        title: const Text('OCR 복용약 등록',
            style: TextStyle(fontWeight: FontWeight.bold)),
        backgroundColor: AppTheme.backgroundSlate,
        surfaceTintColor: Colors.transparent,
        actions: [
          TextButton.icon(
            onPressed: _isProcessing
                ? null
                : () {
                    setState(() {
                      _capturedImagePath = null;
                      _candidates = [];
                      _selectedItemSeqs.clear();
                      _extractedText = null;
                      _interactionMessage = null;
                      _riskLevel = null;
                    });
                  },
            icon: const Icon(LucideIcons.camera, size: 18),
            label: const Text('다시 촬영'),
          ),
        ],
      ),
      body: Column(
        children: [
          SizedBox(
            height: 210,
            width: double.infinity,
            child: Image.file(File(_capturedImagePath!), fit: BoxFit.cover),
          ),
          Expanded(
            child: _isProcessing
                ? const Center(
                    child: CircularProgressIndicator(
                      color: AppTheme.primaryBlue,
                    ),
                  )
                : _candidates.isEmpty
                    ? _buildNoCandidateState()
                    : _buildCandidateList(),
          ),
          if (_candidates.isNotEmpty) _buildBottomActionBar(),
        ],
      ),
    );
  }

  Widget _buildNoCandidateState() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(28),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(LucideIcons.fileSearch, size: 58, color: Colors.grey[400]),
            const SizedBox(height: 16),
            const Text(
              '인식된 약 후보가 없습니다.',
              style: TextStyle(fontWeight: FontWeight.bold, fontSize: 17),
            ),
            const SizedBox(height: 8),
            Text(
              '처방봉투의 약 이름 영역이 빛 반사 없이 보이도록 다시 촬영해주세요.',
              textAlign: TextAlign.center,
              style: TextStyle(color: Colors.grey[600], height: 1.4),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildCandidateList() {
    return ListView(
      padding: const EdgeInsets.all(20),
      children: [
        const Text(
          '인식된 약 후보',
          style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 6),
        Text(
          '등록할 약만 선택해주세요. 같은 약 이름에서 여러 후보가 나오면 실제 처방봉투와 가장 가까운 항목을 고르면 됩니다.',
          style: TextStyle(color: Colors.grey[600], height: 1.4),
        ),
        if (_interactionMessage != null) ...[
          const SizedBox(height: 14),
          _buildInteractionSummary(),
        ],
        const SizedBox(height: 14),
        ..._candidates.map(_buildCandidateTile),
        if (_extractedText != null && _extractedText!.trim().isNotEmpty) ...[
          const SizedBox(height: 12),
          ExpansionTile(
            tilePadding: EdgeInsets.zero,
            title: const Text('OCR 원문 보기'),
            children: [
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(
                  _extractedText!,
                  style: TextStyle(color: Colors.grey[700], height: 1.4),
                ),
              ),
            ],
          ),
        ],
      ],
    );
  }

  Widget _buildInteractionSummary() {
    final color = _riskLevel == 'risk'
        ? Colors.redAccent
        : _riskLevel == 'caution'
            ? Colors.orange
            : AppTheme.primaryBlue;
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: color.withValues(alpha: 0.18)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(LucideIcons.shieldCheck, color: color, size: 20),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              _interactionMessage!,
              style: TextStyle(color: Colors.grey[800], height: 1.4),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildCandidateTile(Map<String, dynamic> candidate) {
    final itemSeq = candidate['item_seq']?.toString() ?? '';
    final isSelected = _selectedItemSeqs.contains(itemSeq);

    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
      ),
      child: CheckboxListTile(
        value: isSelected,
        onChanged: (value) {
          setState(() {
            if (value == true) {
              _selectedItemSeqs.add(itemSeq);
            } else {
              _selectedItemSeqs.remove(itemSeq);
            }
          });
        },
        activeColor: AppTheme.primaryBlue,
        title: Text(
          candidate['drug_name']?.toString() ?? '이름 없음',
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
        subtitle: Padding(
          padding: const EdgeInsets.only(top: 4),
          child: Text(
            [
              candidate['manufacturer']?.toString(),
              'OCR: ${candidate['source_drug_name'] ?? '-'}',
            ].where((value) => value != null && value.isNotEmpty).join('\n'),
            style: TextStyle(color: Colors.grey[600], height: 1.35),
          ),
        ),
        controlAffinity: ListTileControlAffinity.leading,
      ),
    );
  }

  Widget _buildBottomActionBar() {
    final selectedCount = _selectedItemSeqs.length;
    return SafeArea(
      top: false,
      child: Container(
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 16),
        decoration: const BoxDecoration(
          color: Colors.white,
          boxShadow: [
            BoxShadow(
              color: Color(0x14000000),
              blurRadius: 16,
              offset: Offset(0, -4),
            ),
          ],
        ),
        child: SizedBox(
          width: double.infinity,
          height: 52,
          child: ElevatedButton.icon(
            onPressed: selectedCount == 0 || _isRegistering
                ? null
                : _registerSelectedMedications,
            icon: _isRegistering
                ? const SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(LucideIcons.checkCircle2),
            label: Text(
              selectedCount == 0 ? '등록할 약을 선택하세요' : '$selectedCount개 약 등록',
            ),
            style: ElevatedButton.styleFrom(
              backgroundColor: AppTheme.primaryBlue,
              foregroundColor: Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
