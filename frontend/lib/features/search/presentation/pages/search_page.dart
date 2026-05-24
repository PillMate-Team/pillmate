import 'package:flutter/material.dart';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/network/api_client.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';
import 'package:pillmate_flutter/features/search/presentation/pages/medication_details_page.dart';

class SearchPage extends StatefulWidget {
  final int userId;

  const SearchPage({super.key, required this.userId});

  @override
  State<SearchPage> createState() => _SearchPageState();
}

class _SearchPageState extends State<SearchPage> {
  final TextEditingController _searchController = TextEditingController();
  final ApiClient _apiClient = ApiClient();
  List<dynamic> _searchResults = [];
  bool _isLoading = false;

  // 🔍 약 검색 API 호출
  Future<void> _performSearch() async {
    final query = _searchController.text.trim();
    if (query.isEmpty) return;

    setState(() => _isLoading = true);

    try {
      final response = await _apiClient.get(
        '/medications/search/drug',
        queryParameters: {'item_name': query},
      );
      setState(() {
        _searchResults = response.data;
        _isLoading = false;
      });
    } catch (e) {
      setState(() => _isLoading = false);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text("검색 중 오류가 발생했습니다.")),
        );
      }
    }
  }

  // ➕ [+] 버튼 클릭 시 백엔드 보관함에 약 추가 API 호출
// ➕ [+] 버튼 클릭 시 백엔드 보관함에 약 추가 API 호출
  Future<void> _addToCabinet(Map<String, dynamic> item) async {
    final String url = '/users/${widget.userId}/medications/from-external';

    try {
      // 💡 백엔드 Request body 스키마 규격에 완벽하게 맞춤 매핑
      final bodyData = {
        "item_seq": item['itemSeq']?.toString() ?? "", // 약 고유번호
        "dosage": "1정", // 기본값 설정 (필요시 유동적으로 변경)
        "frequency": "매일", // 기본값 설정
        "drug_name": item['itemName']?.toString() ?? "이름 없음", // 약 이름
        "manufacturer": item['entpName']?.toString() ?? "제조사 정보 없음", // 제조사
        "efficacy": item['efcyQesitm']?.toString() ??
            "효능 정보 없음", // 효능 (공공데이터 표준 Key 매핑)
        "warning": item['atpnQesitm']?.toString() ??
            "주의사항 정보 없음", // 주의사항 (공공데이터 표준 Key 매핑)
      };

      print("▶️ 백엔드로 보내는 Request Body: $bodyData"); // 디버깅용 로그

      await _apiClient.post(url, data: bodyData);

      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text("${item['itemName'] ?? '선택한 약'}이(가) 보관함에 추가되었습니다."),
            backgroundColor: AppTheme.primaryBlue,
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text("보관함 약 추가에 실패했습니다."),
            backgroundColor: Colors.redAccent,
          ),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.backgroundSlate,
      appBar: AppBar(
        title: const Text(
          "약 검색",
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
        backgroundColor: Colors.white,
        surfaceTintColor: Colors.transparent,
      ),
      body: Column(
        children: [
          _buildSearchBar(),
          Expanded(
            child: _isLoading
                ? const Center(
                    child: CircularProgressIndicator(
                      color: AppTheme.primaryBlue,
                    ),
                  )
                : _searchResults.isEmpty
                    ? _buildEmptyState()
                    : _buildResultList(),
          ),
        ],
      ),
    );
  }

  Widget _buildSearchBar() {
    return Container(
      padding: const EdgeInsets.all(16),
      color: Colors.white,
      child: TextField(
        controller: _searchController,
        onSubmitted: (_) => _performSearch(),
        decoration: InputDecoration(
          hintText: "약 이름을 입력하세요 (예: 타이레놀)",
          prefixIcon: const Icon(
            LucideIcons.search,
            color: AppTheme.primaryBlue,
          ),
          suffixIcon: IconButton(
            icon: const Icon(
              LucideIcons.arrowRight,
              color: AppTheme.primaryBlue,
            ),
            onPressed: _performSearch,
          ),
          filled: true,
          fillColor: AppTheme.backgroundSlate,
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(15),
            borderSide: BorderSide.none,
          ),
          contentPadding: const EdgeInsets.symmetric(vertical: 12),
        ),
      ),
    );
  }

  Widget _buildEmptyState() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(LucideIcons.pill, size: 64, color: Colors.grey[300]),
          const SizedBox(height: 16),
          const Text("검색 결과가 없습니다.", style: TextStyle(color: Colors.grey)),
        ],
      ),
    );
  }

  Widget _buildResultList() {
    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: _searchResults.length,
      itemBuilder: (context, index) {
        final item = _searchResults[index];
        return _buildDrugCard(item);
      },
    );
  }

  Widget _buildDrugCard(Map<String, dynamic> item) {
    final imageUrl = item['itemImage'];

    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.03),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: InkWell(
        onTap: () {
          Navigator.push(
            context,
            MaterialPageRoute(
              builder: (context) => MedicationDetailsPage(medication: item),
            ),
          );
        },
        borderRadius: BorderRadius.circular(20),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(12),
                child: imageUrl != null && imageUrl != ""
                    ? Image.network(
                        imageUrl,
                        width: 70,
                        height: 70,
                        fit: BoxFit.cover,
                        errorBuilder: (_, __, ___) => _buildPlaceholderImage(),
                      )
                    : _buildPlaceholderImage(),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      item['itemName'] ?? "이름 없음",
                      style: const TextStyle(
                        fontWeight: FontWeight.bold,
                        fontSize: 16,
                      ),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      item['entpName'] ?? "제조사 정보 없음",
                      style: TextStyle(color: Colors.grey[600], fontSize: 13),
                    ),
                    const SizedBox(height: 8),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 8,
                        vertical: 2,
                      ),
                      decoration: BoxDecoration(
                        color: AppTheme.secondaryBlue,
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Text(
                        item['spcltyPblc'] ?? "일반의약품",
                        style: const TextStyle(
                          color: AppTheme.primaryBlue,
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              IconButton(
                onPressed: () => _addToCabinet(item),
                icon: const Icon(
                  LucideIcons.plusCircle,
                  color: AppTheme.primaryBlue,
                  size: 28,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildPlaceholderImage() {
    return Container(
      width: 70,
      height: 70,
      color: AppTheme.secondaryBlue,
      child: const Icon(LucideIcons.pill, color: AppTheme.primaryBlue),
    );
  }
}
