import '../models/user.dart';
import '../utils/api_client.dart';

class AuthService {
  final ApiClient _api = ApiClient();

  Future<Map<String, dynamic>> login({
    required String email,
    required String password,
  }) async {
    final response = await _api.post(
      '/auth/login',
      body: {
        'email': email,
        'password': password,
      },
      requireAuth: false,
    );
    return response;
  }

  Future<Map<String, dynamic>> signup({
    required String fullName,
    required String email,
    required String password,
    String? companyName,
    String? phone,
  }) async {
    final response = await _api.post(
      '/auth/signup',
      body: {
        'full_name': fullName,
        'email': email,
        'password': password,
        if (companyName != null) 'company_name': companyName,
        if (phone != null) 'phone': phone,
      },
      requireAuth: false,
    );
    return response;
  }

  Future<User> getProfile() async {
    final response = await _api.get('/auth/me');
    return User.fromJson(response['user'] ?? response);
  }

  Future<User> updateProfile({
    String? fullName,
    String? phone,
    String? avatarUrl,
  }) async {
    final body = <String, dynamic>{};
    if (fullName != null) body['full_name'] = fullName;
    if (phone != null) body['phone'] = phone;
    if (avatarUrl != null) body['avatar_url'] = avatarUrl;

    final response = await _api.put('/auth/me', body: body);
    return User.fromJson(response['user'] ?? response);
  }

  Future<void> changePassword({
    required String currentPassword,
    required String newPassword,
  }) async {
    await _api.post('/auth/change-password', body: {
      'current_password': currentPassword,
      'new_password': newPassword,
    });
  }

  Future<void> forgotPassword({required String email}) async {
    await _api.post(
      '/auth/forgot-password',
      body: {'email': email},
      requireAuth: false,
    );
  }

  Future<void> logout() async {
    try {
      await _api.post('/auth/logout');
    } catch (_) {
      // Ignore errors on logout
    }
    await _api.clearTokens();
  }
}
