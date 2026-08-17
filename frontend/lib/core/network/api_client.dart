import 'package:dio/dio.dart';

class ApiClient {
  late final Dio _dio;

  ApiClient({bool isAI = false}) {
    _dio = Dio(
      BaseOptions(
        baseUrl: isAI ? 'http://192.168.55.70:8001' : 'http://192.168.55.70:8000',
        connectTimeout: const Duration(seconds: 10),
        receiveTimeout: const Duration(seconds: 10),
        headers: {
          'Content-Type': 'application/json',
        },
      ),
    );
  }

  Future<Response> get(
    String path, {
    Map<String, dynamic>? queryParameters,
  }) async {
    return await _dio.get(
      path,
      queryParameters: queryParameters,
    );
  }

  Future<Response> post(
    String path, {
    dynamic data,
    Map<String, dynamic>? queryParameters,
  }) async {
    return await _dio.post(path, data: data, queryParameters: queryParameters);
  }

  Future<Response> patch(
    String path, {
    dynamic data,
  }) async {
    return await _dio.patch(
      path,
      data: data,
    );
  }
}
