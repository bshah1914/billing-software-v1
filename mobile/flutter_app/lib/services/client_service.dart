import '../models/client.dart';
import '../utils/api_client.dart';

class ClientService {
  final ApiClient _api = ApiClient();

  Future<List<Client>> getClients({
    String? search,
    int page = 1,
    int limit = 20,
    bool? isActive,
  }) async {
    final params = <String, String>{
      'page': page.toString(),
      'limit': limit.toString(),
    };
    if (search != null && search.isNotEmpty) params['search'] = search;
    if (isActive != null) params['is_active'] = isActive.toString();

    final response = await _api.get('/clients', queryParams: params);
    final items = response['clients'] ?? response['data'] ?? response['items'] ?? [];
    return (items as List).map((e) => Client.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<Client> getClient(int id) async {
    final response = await _api.get('/clients/$id');
    return Client.fromJson(response['client'] ?? response);
  }

  Future<Client> createClient({
    required String name,
    required String email,
    String? contactPerson,
    String? phone,
    String? website,
    String? taxNumber,
    String? addressLine1,
    String? addressLine2,
    String? city,
    String? state,
    String? postalCode,
    String? country,
    String? notes,
  }) async {
    final response = await _api.post('/clients', body: {
      'name': name,
      'email': email,
      if (contactPerson != null) 'contact_person': contactPerson,
      if (phone != null) 'phone': phone,
      if (website != null) 'website': website,
      if (taxNumber != null) 'tax_number': taxNumber,
      if (addressLine1 != null) 'address_line_1': addressLine1,
      if (addressLine2 != null) 'address_line_2': addressLine2,
      if (city != null) 'city': city,
      if (state != null) 'state': state,
      if (postalCode != null) 'postal_code': postalCode,
      if (country != null) 'country': country,
      if (notes != null) 'notes': notes,
    });
    return Client.fromJson(response['client'] ?? response);
  }

  Future<Client> updateClient(
    int id, {
    String? name,
    String? email,
    String? contactPerson,
    String? phone,
    String? website,
    String? taxNumber,
    String? addressLine1,
    String? addressLine2,
    String? city,
    String? state,
    String? postalCode,
    String? country,
    String? notes,
    bool? isActive,
  }) async {
    final body = <String, dynamic>{};
    if (name != null) body['name'] = name;
    if (email != null) body['email'] = email;
    if (contactPerson != null) body['contact_person'] = contactPerson;
    if (phone != null) body['phone'] = phone;
    if (website != null) body['website'] = website;
    if (taxNumber != null) body['tax_number'] = taxNumber;
    if (addressLine1 != null) body['address_line_1'] = addressLine1;
    if (addressLine2 != null) body['address_line_2'] = addressLine2;
    if (city != null) body['city'] = city;
    if (state != null) body['state'] = state;
    if (postalCode != null) body['postal_code'] = postalCode;
    if (country != null) body['country'] = country;
    if (notes != null) body['notes'] = notes;
    if (isActive != null) body['is_active'] = isActive;

    final response = await _api.put('/clients/$id', body: body);
    return Client.fromJson(response['client'] ?? response);
  }

  Future<void> deleteClient(int id) async {
    await _api.delete('/clients/$id');
  }
}
