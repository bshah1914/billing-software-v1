import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;
import 'constants.dart';

class ApiException implements Exception {
  final int statusCode;
  final String message;
  final Map<String, dynamic>? errors;

  ApiException({
    required this.statusCode,
    required this.message,
    this.errors,
  });

  @override
  String toString() => 'ApiException($statusCode): $message';

  bool get isUnauthorized => statusCode == 401;
  bool get isForbidden => statusCode == 403;
  bool get isNotFound => statusCode == 404;
  bool get isValidationError => statusCode == 422;
  bool get isServerError => statusCode >= 500;
}

class ApiClient {
  static final ApiClient _instance = ApiClient._internal();
  factory ApiClient() => _instance;
  ApiClient._internal();

  final http.Client _httpClient = http.Client();
  final FlutterSecureStorage _storage = const FlutterSecureStorage();

  static const String _accessTokenKey = 'access_token';
  static const String _refreshTokenKey = 'refresh_token';

  String? _accessToken;
  String? _refreshToken;
  bool _isRefreshing = false;
  final List<Completer<void>> _refreshQueue = [];

  VoidCallback? onUnauthorized;

  String get baseUrl => AppConstants.apiBaseUrl;

  Future<void> init() async {
    _accessToken = await _storage.read(key: _accessTokenKey);
    _refreshToken = await _storage.read(key: _refreshTokenKey);
  }

  Future<void> setTokens({
    required String accessToken,
    String? refreshToken,
  }) async {
    _accessToken = accessToken;
    _refreshToken = refreshToken;
    await _storage.write(key: _accessTokenKey, value: accessToken);
    if (refreshToken != null) {
      await _storage.write(key: _refreshTokenKey, value: refreshToken);
    }
  }

  Future<void> clearTokens() async {
    _accessToken = null;
    _refreshToken = null;
    await _storage.delete(key: _accessTokenKey);
    await _storage.delete(key: _refreshTokenKey);
  }

  bool get hasToken => _accessToken != null;

  Map<String, String> _buildHeaders({
    bool requireAuth = true,
    Map<String, String>? extraHeaders,
  }) {
    final headers = <String, String>{
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    };
    if (requireAuth && _accessToken != null) {
      headers['Authorization'] = 'Bearer $_accessToken';
    }
    if (extraHeaders != null) {
      headers.addAll(extraHeaders);
    }
    return headers;
  }

  Future<Map<String, dynamic>> get(
    String path, {
    Map<String, String>? queryParams,
    bool requireAuth = true,
  }) async {
    return _request(
      method: 'GET',
      path: path,
      queryParams: queryParams,
      requireAuth: requireAuth,
    );
  }

  Future<Map<String, dynamic>> post(
    String path, {
    Map<String, dynamic>? body,
    bool requireAuth = true,
  }) async {
    return _request(
      method: 'POST',
      path: path,
      body: body,
      requireAuth: requireAuth,
    );
  }

  Future<Map<String, dynamic>> put(
    String path, {
    Map<String, dynamic>? body,
    bool requireAuth = true,
  }) async {
    return _request(
      method: 'PUT',
      path: path,
      body: body,
      requireAuth: requireAuth,
    );
  }

  Future<Map<String, dynamic>> patch(
    String path, {
    Map<String, dynamic>? body,
    bool requireAuth = true,
  }) async {
    return _request(
      method: 'PATCH',
      path: path,
      body: body,
      requireAuth: requireAuth,
    );
  }

  Future<Map<String, dynamic>> delete(
    String path, {
    bool requireAuth = true,
  }) async {
    return _request(
      method: 'DELETE',
      path: path,
      requireAuth: requireAuth,
    );
  }

  Future<List<int>> getBytes(
    String path, {
    bool requireAuth = true,
  }) async {
    final uri = Uri.parse('$baseUrl$path');
    final headers = _buildHeaders(requireAuth: requireAuth);

    try {
      final response = await _httpClient
          .get(uri, headers: headers)
          .timeout(AppConstants.requestTimeout);

      if (response.statusCode == 401 && requireAuth) {
        final refreshed = await _tryRefreshToken();
        if (refreshed) {
          final retryHeaders = _buildHeaders(requireAuth: requireAuth);
          final retryResponse = await _httpClient
              .get(uri, headers: retryHeaders)
              .timeout(AppConstants.requestTimeout);
          if (retryResponse.statusCode >= 200 && retryResponse.statusCode < 300) {
            return retryResponse.bodyBytes;
          }
        }
        onUnauthorized?.call();
        throw ApiException(statusCode: 401, message: 'Unauthorized');
      }

      if (response.statusCode >= 200 && response.statusCode < 300) {
        return response.bodyBytes;
      }

      throw ApiException(
        statusCode: response.statusCode,
        message: 'Failed to fetch file',
      );
    } on SocketException {
      throw ApiException(statusCode: 0, message: 'No internet connection');
    } on TimeoutException {
      throw ApiException(statusCode: 0, message: 'Request timed out');
    }
  }

  Future<Map<String, dynamic>> _request({
    required String method,
    required String path,
    Map<String, dynamic>? body,
    Map<String, String>? queryParams,
    bool requireAuth = true,
  }) async {
    Uri uri = Uri.parse('$baseUrl$path');
    if (queryParams != null && queryParams.isNotEmpty) {
      uri = uri.replace(queryParameters: queryParams);
    }

    final headers = _buildHeaders(requireAuth: requireAuth);

    try {
      http.Response response;
      final encodedBody = body != null ? jsonEncode(body) : null;

      switch (method) {
        case 'GET':
          response = await _httpClient
              .get(uri, headers: headers)
              .timeout(AppConstants.requestTimeout);
          break;
        case 'POST':
          response = await _httpClient
              .post(uri, headers: headers, body: encodedBody)
              .timeout(AppConstants.requestTimeout);
          break;
        case 'PUT':
          response = await _httpClient
              .put(uri, headers: headers, body: encodedBody)
              .timeout(AppConstants.requestTimeout);
          break;
        case 'PATCH':
          response = await _httpClient
              .patch(uri, headers: headers, body: encodedBody)
              .timeout(AppConstants.requestTimeout);
          break;
        case 'DELETE':
          response = await _httpClient
              .delete(uri, headers: headers)
              .timeout(AppConstants.requestTimeout);
          break;
        default:
          throw ApiException(statusCode: 0, message: 'Invalid HTTP method');
      }

      return _handleResponse(response, method, path, body, queryParams, requireAuth);
    } on SocketException {
      throw ApiException(statusCode: 0, message: 'No internet connection. Please check your network.');
    } on TimeoutException {
      throw ApiException(statusCode: 0, message: 'Request timed out. Please try again.');
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(statusCode: 0, message: 'Unexpected error: ${e.toString()}');
    }
  }

  Future<Map<String, dynamic>> _handleResponse(
    http.Response response,
    String method,
    String path,
    Map<String, dynamic>? body,
    Map<String, String>? queryParams,
    bool requireAuth,
  ) async {
    if (response.statusCode == 401 && requireAuth) {
      final refreshed = await _tryRefreshToken();
      if (refreshed) {
        return _request(
          method: method,
          path: path,
          body: body,
          queryParams: queryParams,
          requireAuth: requireAuth,
        );
      }
      onUnauthorized?.call();
      throw ApiException(statusCode: 401, message: 'Session expired. Please log in again.');
    }

    if (response.statusCode == 204) {
      return {'success': true};
    }

    Map<String, dynamic> responseData;
    try {
      responseData = jsonDecode(response.body) as Map<String, dynamic>;
    } catch (_) {
      responseData = {'raw': response.body};
    }

    if (response.statusCode >= 200 && response.statusCode < 300) {
      return responseData;
    }

    final message = responseData['detail'] ??
        responseData['message'] ??
        responseData['error'] ??
        'Request failed with status ${response.statusCode}';

    throw ApiException(
      statusCode: response.statusCode,
      message: message is String ? message : jsonEncode(message),
      errors: responseData['errors'] is Map
          ? Map<String, dynamic>.from(responseData['errors'])
          : null,
    );
  }

  Future<bool> _tryRefreshToken() async {
    if (_refreshToken == null) return false;

    if (_isRefreshing) {
      final completer = Completer<void>();
      _refreshQueue.add(completer);
      await completer.future;
      return _accessToken != null;
    }

    _isRefreshing = true;

    try {
      final uri = Uri.parse('$baseUrl/auth/refresh');
      final response = await _httpClient.post(
        uri,
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'refresh_token': _refreshToken}),
      ).timeout(AppConstants.requestTimeout);

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        await setTokens(
          accessToken: data['access_token'],
          refreshToken: data['refresh_token'] ?? _refreshToken,
        );
        for (final completer in _refreshQueue) {
          completer.complete();
        }
        _refreshQueue.clear();
        _isRefreshing = false;
        return true;
      } else {
        await clearTokens();
        for (final completer in _refreshQueue) {
          completer.complete();
        }
        _refreshQueue.clear();
        _isRefreshing = false;
        return false;
      }
    } catch (e) {
      await clearTokens();
      for (final completer in _refreshQueue) {
        completer.complete();
      }
      _refreshQueue.clear();
      _isRefreshing = false;
      return false;
    }
  }

  void dispose() {
    _httpClient.close();
  }
}
