import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

import 'package:gmao_app/models/work_order.dart';
import 'package:gmao_app/models/equipment.dart';
import 'package:gmao_app/models/spare_part.dart';
import 'package:gmao_app/models/purchase_order.dart';
import 'package:gmao_app/models/predictive.dart';
import 'package:gmao_app/models/dashboard.dart';
import 'package:gmao_app/models/admin.dart';
import 'package:gmao_app/services/demo_data.dart';

/// Thrown for any failed call to the EMDS World backend; [message] is
/// already a user-presentable string (backend `detail`, or a fallback).
class ApiException implements Exception {
  final String message;
  ApiException(this.message);
  @override
  String toString() => message;
}

/// Talks to the EMDS World FastAPI backend (see backend/app/main.py and
/// backend/app/routers/work_orders.py). Endpoints and field names below are
/// kept in lockstep with backend/app/schemas/schemas.py and with
/// frontend/src/services/api.ts, which drives the same endpoints from the
/// web app.
class Network {
  /// Web (Chrome/Edge) and the iOS simulator both reach the host machine via
  /// plain 'localhost'; the Android emulator instead needs 10.0.2.2, its
  /// alias for the host's localhost. A physical phone on the same Wi-Fi as
  /// the backend needs the computer's actual LAN IP instead, e.g.
  /// 'http://192.168.1.20:8000/api' — swap it in manually for that case.
  static String get _baseUrl {
    if (kIsWeb) return 'http://localhost:8000/api';
    if (Platform.isAndroid) return 'http://10.0.2.2:8000/api';
    return 'http://localhost:8000/api';
  }

  /// Base URL for server-hosted files (equipment photos, etc.), i.e. _baseUrl
  /// without the trailing '/api'.
  static String get origin => _baseUrl.substring(0, _baseUrl.length - '/api'.length);

  /// "Mode démo": every method below returns/mutates the in-memory fixtures
  /// from [DemoData] instead of making an HTTP call, so the app is fully
  /// usable with no backend, no Wi-Fi and no internet connection at all.
  /// Data resets on next app launch.
  static bool demoMode = false;

  static String? _cachedToken;

  Future<String?> _token() async {
    if (_cachedToken != null) return _cachedToken;
    final prefs = await SharedPreferences.getInstance();
    _cachedToken = prefs.getString('token');
    // Demo mode is a persisted preference (not just in-memory) so it survives
    // an app restart: without this, reopening the app after "Mode démo" would
    // find the stored demo token and think it's logged in, then try (and
    // fail) to call the real backend with it.
    demoMode = prefs.getBool('demo_mode') ?? false;
    return _cachedToken;
  }

  Future<Map<String, String>> _headers() async {
    final token = await _token();
    return {
      'Accept': 'application/json',
      if (token != null) 'Authorization': 'Bearer $token',
    };
  }

  Future<bool> isLoggedIn() async => (await _token()) != null;

  Future<String?> currentRole() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString('role');
  }

  Future<String?> currentFullName() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString('full_name');
  }

  Future<String?> currentUsername() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString('username');
  }

  /// POST /auth/login (OAuth2 password form, not JSON — this is a FastAPI
  /// `OAuth2PasswordRequestForm` endpoint). Stores the JWT on success.
  Future<void> login(String username, String password) async {
    demoMode = false;
    final response = await http.post(
      Uri.parse('$_baseUrl/auth/login'),
      headers: {'Content-Type': 'application/x-www-form-urlencoded'},
      body: {'username': username, 'password': password},
    );
    final body = _decode(response);
    if (response.statusCode != 200) {
      throw ApiException(_detail(body) ?? "Nom d'utilisateur ou mot de passe incorrect.");
    }
    if (body['requires_email_otp'] == true) {
      throw ApiException(
          "Ce compte nécessite un code de connexion par SMS, non pris en charge dans l'application mobile pour le moment. Connectez-vous depuis le site web.");
    }
    final token = body['access_token'] as String?;
    if (token == null) {
      throw ApiException('Réponse de connexion invalide.');
    }
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('token', token);
    await prefs.setString('username', (body['username'] ?? username) as String);
    await prefs.setString('role', (body['role'] ?? '') as String);
    await prefs.setString('full_name', (body['full_name'] ?? '') as String);
    await prefs.remove('demo_mode');
    _cachedToken = token;
  }

  /// Local-only: the backend is stateless JWT with no server-side logout
  /// endpoint, so "logging out" just means discarding the token on-device.
  Future<void> logout() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove('token');
    await prefs.remove('username');
    await prefs.remove('role');
    await prefs.remove('full_name');
    await prefs.remove('demo_mode');
    _cachedToken = null;
    demoMode = false;
  }

  /// Enters "Mode démo": no request ever leaves the device from this point
  /// on, every screen is backed by [DemoData] instead. Logs in as Admin so
  /// every section of the app (dashboard, suppliers, reports, users, audit
  /// log) is reachable from the drawer.
  Future<void> loginDemo() async {
    demoMode = true;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool('demo_mode', true);
    await prefs.setString('token', 'demo-token');
    await prefs.setString('username', 'demo');
    await prefs.setString('role', 'Admin');
    await prefs.setString('full_name', 'Utilisateur Démo');
    _cachedToken = 'demo-token';
  }

  /// GET /work-orders/ — the backend already scopes this to "my assigned
  /// work orders" automatically for the Technicien role.
  Future<List<WorkOrder>> getWorkOrders() async {
    if (demoMode) return DemoData.workOrders.map((e) => WorkOrder.fromJson(e)).toList();
    final response = await http.get(Uri.parse('$_baseUrl/work-orders/'), headers: await _headers());
    _throwIfError(response);
    final List data = jsonDecode(utf8.decode(response.bodyBytes)) as List;
    return data.map((e) => WorkOrder.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<WorkOrder> getWorkOrder(int id) async {
    if (demoMode) {
      final wo = DemoData.findWorkOrder(id);
      if (wo == null) throw ApiException('Intervention introuvable.');
      return WorkOrder.fromJson(wo);
    }
    final response = await http.get(Uri.parse('$_baseUrl/work-orders/$id'), headers: await _headers());
    _throwIfError(response);
    return WorkOrder.fromJson(_decode(response));
  }

  /// POST /work-orders/{id}/initialize-checklist — seeds the checklist from
  /// the equipment's maintenance plan (or sane defaults) the first time a
  /// technician opens a work order that doesn't have one yet.
  Future<WorkOrder> initializeChecklist(int id) async {
    if (demoMode) return getWorkOrder(id); // demo fixtures already carry a checklist
    final response = await http.post(Uri.parse('$_baseUrl/work-orders/$id/initialize-checklist'), headers: await _headers());
    _throwIfError(response);
    return WorkOrder.fromJson(_decode(response));
  }

  /// PUT /work-orders/checklist-item/{id} — `checked` plus type-specific
  /// extras (numeric_value for "number" items, pass_fail for "pass_fail"
  /// items) are sent as query parameters, matching the backend route
  /// signature (see work_orders.py:update_checklist).
  Future<ChecklistItem> updateChecklistItem(
    int itemId,
    bool checked, {
    double? numericValue,
    String? passFail,
  }) async {
    if (demoMode) {
      final item = DemoData.findChecklistItem(itemId);
      if (item == null) throw ApiException('Élément de checklist introuvable.');
      item['checked'] = checked;
      if (numericValue != null) item['numeric_value'] = numericValue;
      if (passFail != null) item['pass_fail'] = passFail;
      return ChecklistItem.fromJson(item);
    }
    final params = <String, String>{'checked': checked.toString()};
    if (numericValue != null) params['numeric_value'] = numericValue.toString();
    if (passFail != null) params['pass_fail'] = passFail;
    final uri = Uri.parse('$_baseUrl/work-orders/checklist-item/$itemId').replace(queryParameters: params);
    final response = await http.put(uri, headers: await _headers());
    _throwIfError(response);
    return ChecklistItem.fromJson(_decode(response));
  }

  /// POST /work-orders/{id}/close — multipart: closes the work order in one
  /// call with the technician's signature (base64 PNG), optional closing
  /// photo, and worked duration. The backend rejects this if any non-
  /// signature checklist item is still unchecked.
  Future<void> closeWorkOrder(
    int id, {
    required double actualDuration,
    required Uint8List signaturePng,
    String? comment,
    String? technicianName,
    File? photo,
  }) async {
    if (demoMode) {
      final wo = DemoData.findWorkOrder(id);
      if (wo == null) throw ApiException('Intervention introuvable.');
      final actionable = (wo['checklist_items'] as List).where((i) => i['type'] != 'signature');
      if (actionable.any((i) => i['checked'] != true)) {
        throw ApiException('Checklist incomplète.');
      }
      wo['status'] = 'Terminée';
      wo['actual_duration'] = actualDuration;
      wo['closed_at'] = DateTime.now().toIso8601String();
      return;
    }
    final request = http.MultipartRequest('POST', Uri.parse('$_baseUrl/work-orders/$id/close'));
    final token = await _token();
    if (token != null) request.headers['Authorization'] = 'Bearer $token';
    request.fields['actual_duration'] = actualDuration.toString();
    request.fields['signature'] = base64Encode(signaturePng);
    if (comment != null && comment.trim().isNotEmpty) request.fields['comment'] = comment.trim();
    if (technicianName != null && technicianName.trim().isNotEmpty) {
      request.fields['technician_name'] = technicianName.trim();
    }
    if (photo != null) {
      request.files.add(await http.MultipartFile.fromPath('photo', photo.path));
    }
    final streamed = await request.send();
    final response = await http.Response.fromStream(streamed);
    if (response.statusCode != 200) {
      throw ApiException(_detail(_decode(response)) ?? "Impossible de clôturer l'intervention.");
    }
  }

  // ---------------------------------------------------------------------
  // Dashboard (backend/app/routers/dashboard.py) — visible to every role.
  // ---------------------------------------------------------------------

  Future<DashboardKpis> getDashboardKpis() async {
    if (demoMode) return DashboardKpis.fromJson(DemoData.dashboardKpis());
    final response = await http.get(Uri.parse('$_baseUrl/dashboard/kpis'), headers: await _headers());
    _throwIfError(response);
    return DashboardKpis.fromJson(_decode(response));
  }

  // ---------------------------------------------------------------------
  // Equipment (backend/app/routers/equipments.py) — view: all roles;
  // create/update/delete: Admin/Manager only.
  // ---------------------------------------------------------------------

  List<Map<String, dynamic>> _demoFilterEquipments({String? q, String? status, int? categoryId}) {
    return DemoData.equipments.where((e) {
      if (q != null && q.isNotEmpty) {
        final needle = q.toLowerCase();
        if (!(e['name'] as String).toLowerCase().contains(needle) && !(e['equipment_id'] as String).toLowerCase().contains(needle)) {
          return false;
        }
      }
      if (status != null && status.isNotEmpty && e['status'] != status) return false;
      if (categoryId != null && e['category_id'] != categoryId) return false;
      return true;
    }).toList();
  }

  Future<List<Equipment>> getEquipments({String? q, String? status}) async {
    if (demoMode) {
      return _demoFilterEquipments(q: q, status: status)
          .map((e) => Equipment.fromJson(DemoData.hydrateEquipment(e)))
          .toList();
    }
    final params = <String, String>{};
    if (q != null && q.isNotEmpty) params['q'] = q;
    if (status != null && status.isNotEmpty) params['status'] = status;
    final uri = Uri.parse('$_baseUrl/equipments/').replace(queryParameters: params.isEmpty ? null : params);
    final response = await http.get(uri, headers: await _headers());
    _throwIfError(response);
    final List data = jsonDecode(utf8.decode(response.bodyBytes)) as List;
    return data.map((e) => Equipment.fromJson(e as Map<String, dynamic>)).toList();
  }

  /// GET /equipments/overview — same endpoint the web app's equipment list
  /// uses (frontend/src/components/Equipment.tsx): richer per-machine data
  /// (photo, supplier, next maintenance date, plan/part counts) than the
  /// plain list above.
  Future<List<Equipment>> getEquipmentsOverview({String? q, String? status, int? categoryId}) async {
    if (demoMode) {
      return _demoFilterEquipments(q: q, status: status, categoryId: categoryId)
          .map((e) => Equipment.fromJson(DemoData.hydrateEquipment(e, overview: true)))
          .toList();
    }
    final params = <String, String>{};
    if (q != null && q.isNotEmpty) params['q'] = q;
    if (status != null && status.isNotEmpty) params['status'] = status;
    if (categoryId != null) params['category_id'] = categoryId.toString();
    final uri = Uri.parse('$_baseUrl/equipments/overview').replace(queryParameters: params.isEmpty ? null : params);
    final response = await http.get(uri, headers: await _headers());
    _throwIfError(response);
    final List data = jsonDecode(utf8.decode(response.bodyBytes)) as List;
    return data.map((e) => Equipment.fromJson(e as Map<String, dynamic>)).toList();
  }

  /// GET /equipments/overview/{id} — single-machine version of
  /// getEquipmentsOverview, used by the detail screen.
  Future<Equipment> getEquipmentOverview(int id) async {
    if (demoMode) {
      final e = DemoData.findEquipment(id);
      if (e == null) throw ApiException('Équipement introuvable.');
      return Equipment.fromJson(DemoData.hydrateEquipment(e, overview: true));
    }
    final response = await http.get(Uri.parse('$_baseUrl/equipments/overview/$id'), headers: await _headers());
    _throwIfError(response);
    return Equipment.fromJson(_decode(response));
  }

  Future<Equipment> getEquipment(int id) async {
    if (demoMode) {
      final e = DemoData.findEquipment(id);
      if (e == null) throw ApiException('Équipement introuvable.');
      return Equipment.fromJson(DemoData.hydrateEquipment(e));
    }
    final response = await http.get(Uri.parse('$_baseUrl/equipments/$id'), headers: await _headers());
    _throwIfError(response);
    return Equipment.fromJson(_decode(response));
  }

  Future<List<NamedRef>> getCategories() async => demoMode
      ? DemoData.categories.map((e) => NamedRef.fromJson(e)).toList()
      : await _getNamedRefList('/equipments/metadata/categories');
  Future<List<NamedRef>> getDepartments() async => demoMode
      ? DemoData.departments.map((e) => NamedRef.fromJson(e)).toList()
      : await _getNamedRefList('/equipments/metadata/departments');
  Future<List<NamedRef>> getLocations() async => demoMode
      ? DemoData.locations.map((e) => NamedRef.fromJson(e)).toList()
      : await _getNamedRefList('/equipments/metadata/locations');

  // Short-lived cache for near-static lookup lists (categories, departments,
  // locations, suppliers, roles): several forms/pages fetch the same list
  // within seconds of each other, so a 60s TTL avoids redundant round trips
  // without risking long-lived staleness if the data changes elsewhere.
  static const _lookupCacheTtl = Duration(seconds: 60);
  static final Map<String, List<dynamic>> _lookupCache = {};
  static final Map<String, DateTime> _lookupCacheTime = {};

  Future<T> _cachedLookup<T>(String key, Future<T> Function() fetch) async {
    final cached = _lookupCache[key];
    final cachedAt = _lookupCacheTime[key];
    if (cached != null && cachedAt != null && DateTime.now().difference(cachedAt) < _lookupCacheTtl) {
      return cached as T;
    }
    final result = await fetch();
    _lookupCache[key] = result as List<dynamic>;
    _lookupCacheTime[key] = DateTime.now();
    return result;
  }

  Future<List<NamedRef>> _getNamedRefList(String path) => _cachedLookup(path, () async {
        final response = await http.get(Uri.parse('$_baseUrl$path'), headers: await _headers());
        _throwIfError(response);
        final List data = jsonDecode(utf8.decode(response.bodyBytes)) as List;
        return data.map((e) => NamedRef.fromJson(e as Map<String, dynamic>)).toList();
      });

  Future<Equipment> createEquipment(Map<String, dynamic> payload) async {
    if (demoMode) {
      final id = DemoData.nextId();
      final raw = <String, dynamic>{
        'id': id,
        'equipment_id': payload['equipment_id'] ?? 'EQ-$id',
        'documents': [],
        'timeline': [],
        ...payload,
      };
      DemoData.equipments.add(raw);
      return Equipment.fromJson(DemoData.hydrateEquipment(raw));
    }
    final response = await http.post(Uri.parse('$_baseUrl/equipments/'),
        headers: await _jsonHeaders(), body: jsonEncode(payload));
    _throwIfError(response);
    return Equipment.fromJson(_decode(response));
  }

  Future<Equipment> updateEquipment(int id, Map<String, dynamic> payload) async {
    if (demoMode) {
      final raw = DemoData.findEquipment(id);
      if (raw == null) throw ApiException('Équipement introuvable.');
      raw.addAll(payload);
      return Equipment.fromJson(DemoData.hydrateEquipment(raw));
    }
    final response = await http.put(Uri.parse('$_baseUrl/equipments/$id'),
        headers: await _jsonHeaders(), body: jsonEncode(payload));
    _throwIfError(response);
    return Equipment.fromJson(_decode(response));
  }

  Future<void> deleteEquipment(int id) async {
    if (demoMode) {
      DemoData.equipments.removeWhere((e) => e['id'] == id);
      return;
    }
    final response = await http.delete(Uri.parse('$_baseUrl/equipments/$id'), headers: await _headers());
    _throwIfError(response);
  }

  // ---------------------------------------------------------------------
  // Spare parts / inventory (backend/app/routers/parts.py) — view: all
  // roles; stock adjust: all roles; create/update/delete: Admin/Manager.
  // ---------------------------------------------------------------------

  Map<String, dynamic> _hydratePart(Map<String, dynamic> raw) =>
      {...raw, 'supplier': DemoData.supplierFor(raw['supplier_id'] as int?)};

  Future<List<SparePart>> getSpareParts() async {
    if (demoMode) return DemoData.spareParts.map((e) => SparePart.fromJson(_hydratePart(e))).toList();
    final response = await http.get(Uri.parse('$_baseUrl/parts/'), headers: await _headers());
    _throwIfError(response);
    final List data = jsonDecode(utf8.decode(response.bodyBytes)) as List;
    return data.map((e) => SparePart.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<SparePart> updateStock(int partId, int quantity) async {
    if (demoMode) {
      final raw = DemoData.findSparePart(partId);
      if (raw == null) throw ApiException('Pièce introuvable.');
      raw['quantity'] = quantity;
      return SparePart.fromJson(_hydratePart(raw));
    }
    final uri = Uri.parse('$_baseUrl/parts/$partId/stock').replace(queryParameters: {'quantity': quantity.toString()});
    final response = await http.put(uri, headers: await _headers());
    _throwIfError(response);
    return SparePart.fromJson(_decode(response));
  }

  Future<SparePart> createSparePart(Map<String, dynamic> payload) async {
    if (demoMode) {
      final raw = <String, dynamic>{'id': DemoData.nextId(), ...payload};
      DemoData.spareParts.add(raw);
      return SparePart.fromJson(_hydratePart(raw));
    }
    final response = await http.post(Uri.parse('$_baseUrl/parts/'), headers: await _jsonHeaders(), body: jsonEncode(payload));
    _throwIfError(response);
    return SparePart.fromJson(_decode(response));
  }

  Future<void> deleteSparePart(int id) async {
    if (demoMode) {
      DemoData.spareParts.removeWhere((p) => p['id'] == id);
      return;
    }
    final response = await http.delete(Uri.parse('$_baseUrl/parts/$id'), headers: await _headers());
    _throwIfError(response);
  }

  // ---------------------------------------------------------------------
  // Suppliers & purchase orders (backend/app/routers/suppliers.py) — view:
  // all roles; mutate: Admin/Manager.
  // ---------------------------------------------------------------------

  Future<List<Supplier>> getSuppliers() async {
    if (demoMode) return DemoData.suppliers.map((e) => Supplier.fromJson(e)).toList();
    return _cachedLookup('/suppliers/', () async {
      final response = await http.get(Uri.parse('$_baseUrl/suppliers/'), headers: await _headers());
      _throwIfError(response);
      final List data = jsonDecode(utf8.decode(response.bodyBytes)) as List;
      return data.map((e) => Supplier.fromJson(e as Map<String, dynamic>)).toList();
    });
  }

  Future<Supplier> createSupplier(Map<String, dynamic> payload) async {
    if (demoMode) {
      final raw = <String, dynamic>{'id': DemoData.nextId(), ...payload};
      DemoData.suppliers.add(raw);
      return Supplier.fromJson(raw);
    }
    final response = await http.post(Uri.parse('$_baseUrl/suppliers/'), headers: await _jsonHeaders(), body: jsonEncode(payload));
    _throwIfError(response);
    _lookupCache.remove('/suppliers/');
    return Supplier.fromJson(_decode(response));
  }

  Future<Supplier> updateSupplier(int id, Map<String, dynamic> payload) async {
    if (demoMode) {
      final raw = DemoData.suppliers.firstWhere((s) => s['id'] == id, orElse: () => throw ApiException('Fournisseur introuvable.'));
      raw.addAll(payload);
      return Supplier.fromJson(raw);
    }
    final response = await http.put(Uri.parse('$_baseUrl/suppliers/$id'), headers: await _jsonHeaders(), body: jsonEncode(payload));
    _throwIfError(response);
    _lookupCache.remove('/suppliers/');
    return Supplier.fromJson(_decode(response));
  }

  Future<List<PurchaseOrder>> getPurchaseOrders() async {
    if (demoMode) return DemoData.purchaseOrders.map((e) => PurchaseOrder.fromJson(e)).toList();
    final response = await http.get(Uri.parse('$_baseUrl/suppliers/purchase-orders/all'), headers: await _headers());
    _throwIfError(response);
    final List data = jsonDecode(utf8.decode(response.bodyBytes)) as List;
    return data.map((e) => PurchaseOrder.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<PurchaseOrder> updatePurchaseOrderStatus(int id, String status) async {
    if (demoMode) {
      final raw = DemoData.purchaseOrders.firstWhere((p) => p['id'] == id, orElse: () => throw ApiException('Commande introuvable.'));
      raw['status'] = status;
      if (status == 'Livré' && raw['delivery_date'] == null) raw['delivery_date'] = DateTime.now().toIso8601String();
      return PurchaseOrder.fromJson(raw);
    }
    final uri = Uri.parse('$_baseUrl/suppliers/purchase-orders/$id/status').replace(queryParameters: {'status': status});
    final response = await http.put(uri, headers: await _headers());
    _throwIfError(response);
    return PurchaseOrder.fromJson(_decode(response));
  }

  Future<PurchaseOrder> createManualPurchaseOrder({required int supplierId, required int partId, required int quantity}) async {
    if (demoMode) {
      final part = DemoData.findSparePart(partId);
      final supplier = DemoData.supplierFor(supplierId);
      if (part == null || supplier == null) throw ApiException('Pièce ou fournisseur introuvable.');
      final unitPrice = part['price'] as double;
      final id = DemoData.nextId();
      final raw = <String, dynamic>{
        'id': id,
        'order_number': 'PO-DEMO-$id',
        'status': 'Besoin',
        'total_amount': unitPrice * quantity,
        'order_date': DateTime.now().toIso8601String(),
        'delivery_date': null,
        'supplier': supplier,
        'items': [
          {'id': id * 10, 'quantity': quantity, 'unit_price': unitPrice, 'spare_part': part},
        ],
      };
      DemoData.purchaseOrders.add(raw);
      return PurchaseOrder.fromJson(raw);
    }
    final uri = Uri.parse('$_baseUrl/suppliers/purchase-orders/create-manual').replace(queryParameters: {
      'supplier_id': supplierId.toString(),
      'part_id': partId.toString(),
      'quantity': quantity.toString(),
    });
    final response = await http.post(uri, headers: await _headers());
    _throwIfError(response);
    return PurchaseOrder.fromJson(_decode(response));
  }

  // ---------------------------------------------------------------------
  // Predictive maintenance (backend/app/routers/predictive.py) — read-only,
  // visible to every role.
  // ---------------------------------------------------------------------

  Future<List<AtRiskEquipment>> getAtRiskEquipment({int limit = 20}) async {
    if (demoMode) {
      final items = DemoData.equipments.map((e) => DemoData.atRiskFor(e)).toList()
        ..sort((a, b) => (b['risk_score'] as double).compareTo(a['risk_score'] as double));
      return items.take(limit).map((e) => AtRiskEquipment.fromJson(e)).toList();
    }
    final uri = Uri.parse('$_baseUrl/predictive/at-risk').replace(queryParameters: {'limit': limit.toString()});
    final response = await http.get(uri, headers: await _headers());
    _throwIfError(response);
    final List data = jsonDecode(utf8.decode(response.bodyBytes)) as List;
    return data.map((e) => AtRiskEquipment.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<EquipmentRisk> getEquipmentRisk(int equipmentId) async {
    if (demoMode) {
      final e = DemoData.findEquipment(equipmentId);
      if (e == null) throw ApiException('Équipement introuvable.');
      return EquipmentRisk.fromJson(DemoData.riskDetailFor(e));
    }
    final response = await http.get(Uri.parse('$_baseUrl/predictive/equipment/$equipmentId'), headers: await _headers());
    _throwIfError(response);
    return EquipmentRisk.fromJson(_decode(response));
  }

  // ---------------------------------------------------------------------
  // Admin: users & audit logs (backend/app/routers/admin.py,
  // backend/app/routers/auth.py) — Admin/Manager can view users; only
  // Admin can create/update users or view audit logs.
  // ---------------------------------------------------------------------

  Future<List<AppUser>> getUsers() async {
    if (demoMode) return DemoData.users.map((e) => AppUser.fromJson(e)).toList();
    final response = await http.get(Uri.parse('$_baseUrl/admin/users'), headers: await _headers());
    _throwIfError(response);
    final List data = jsonDecode(utf8.decode(response.bodyBytes)) as List;
    return data.map((e) => AppUser.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<List<Role>> getRoles() async {
    if (demoMode) return DemoData.roles.map((e) => Role.fromJson(e)).toList();
    return _cachedLookup('/admin/roles', () async {
      final response = await http.get(Uri.parse('$_baseUrl/admin/roles'), headers: await _headers());
      _throwIfError(response);
      final List data = jsonDecode(utf8.decode(response.bodyBytes)) as List;
      return data.map((e) => Role.fromJson(e as Map<String, dynamic>)).toList();
    });
  }

  /// POST /auth/register — despite the path, this is how an Admin creates a
  /// new user account (there is no separate "create user" admin route).
  Future<AppUser> createUser(Map<String, dynamic> payload) async {
    if (demoMode) {
      final role = DemoData.roles.where((r) => r['id'] == payload['role_id']).cast<Map<String, dynamic>?>().firstOrNull;
      final raw = <String, dynamic>{
        'id': DemoData.nextId(),
        'username': payload['username'],
        'email': payload['email'],
        'phone': payload['phone'],
        'full_name': payload['full_name'],
        'is_active': true,
        'role': role,
      };
      DemoData.users.add(raw);
      return AppUser.fromJson(raw);
    }
    final response = await http.post(Uri.parse('$_baseUrl/auth/register'), headers: await _jsonHeaders(), body: jsonEncode(payload));
    _throwIfError(response);
    return AppUser.fromJson(_decode(response));
  }

  Future<AppUser> updateUser(int id, Map<String, dynamic> payload) async {
    if (demoMode) {
      final raw = DemoData.users.firstWhere((u) => u['id'] == id, orElse: () => throw ApiException('Utilisateur introuvable.'));
      raw.addAll(payload);
      return AppUser.fromJson(raw);
    }
    final response = await http.patch(Uri.parse('$_baseUrl/admin/users/$id'), headers: await _jsonHeaders(), body: jsonEncode(payload));
    _throwIfError(response);
    return AppUser.fromJson(_decode(response));
  }

  Future<List<AuditLogEntry>> getAuditLogs({int limit = 100}) async {
    if (demoMode) {
      final sorted = [...DemoData.auditLogs]..sort((a, b) => (b['timestamp'] as String).compareTo(a['timestamp'] as String));
      return sorted.take(limit).map((e) => AuditLogEntry.fromJson(e)).toList();
    }
    final uri = Uri.parse('$_baseUrl/admin/audit-logs').replace(queryParameters: {'limit': limit.toString()});
    final response = await http.get(uri, headers: await _headers());
    _throwIfError(response);
    final List data = jsonDecode(utf8.decode(response.bodyBytes)) as List;
    return data.map((e) => AuditLogEntry.fromJson(e as Map<String, dynamic>)).toList();
  }

  // ---------------------------------------------------------------------
  // ---------------------------------------------------------------------
  // AI assistant (backend/app/routers/assistant.py) — a real LLM (Groq),
  // grounded server-side with live fleet/risk data. Visible to every role.
  // ---------------------------------------------------------------------

  Future<String> sendAssistantMessage(String message, List<Map<String, String>> history) async {
    if (demoMode) {
      await Future.delayed(const Duration(milliseconds: 400));
      final lower = message.toLowerCase();
      if (lower.contains('risque') || lower.contains('critique')) {
        return "En mode démo hors ligne : le Groupe froid (GF-04) et le Chariot élévateur (CE-06) affichent les scores de risque les plus élevés. Connectez l'application au serveur EMDS World pour une analyse basée sur vos données réelles.";
      }
      return "Réponse de démonstration (mode hors ligne, sans connexion au serveur) : je n'ai accès qu'aux données d'exemple de l'application. Connectez-vous au serveur EMDS World pour discuter avec l'assistant IA réel.";
    }
    final response = await http.post(
      Uri.parse('$_baseUrl/assistant/chat'),
      headers: await _jsonHeaders(),
      body: jsonEncode({'message': message, 'history': history}),
    );
    _throwIfError(response);
    return (_decode(response)['reply'] ?? '') as String;
  }

  // ---------------------------------------------------------------------
  // Reports (backend/app/routers/system.py) — blank checklists and the
  // work-order closure report are visible to every role; the xlsx/pdf fleet
  // exports are Admin/Manager only, enforced server-side.
  // ---------------------------------------------------------------------

  /// Downloads the raw bytes of any authenticated report endpoint, e.g.
  /// '/reports/equipments.pdf'. Mirrors frontend/src/services/api.ts's
  /// downloadReport, which does the same authenticated-fetch-then-blob dance
  /// in the browser.
  Future<Uint8List> downloadReport(String path) async {
    if (demoMode) {
      throw ApiException('Les rapports PDF/Excel nécessitent une connexion au serveur EMDS World. Indisponible en mode démo.');
    }
    final uri = Uri.parse('$_baseUrl$path');
    final response = await http.get(uri, headers: await _headers());
    _throwIfError(response);
    return response.bodyBytes;
  }

  Future<Map<String, String>> _jsonHeaders() async {
    final headers = await _headers();
    return {...headers, 'Content-Type': 'application/json'};
  }

  Map<String, dynamic> _decode(http.Response response) {
    if (response.bodyBytes.isEmpty) return {};
    try {
      final decoded = jsonDecode(utf8.decode(response.bodyBytes));
      return decoded is Map<String, dynamic> ? decoded : {};
    } catch (_) {
      return {};
    }
  }

  String? _detail(Map<String, dynamic> body) {
    final detail = body['detail'];
    if (detail is String) return detail;
    return null;
  }

  void _throwIfError(http.Response response) {
    if (response.statusCode == 401) {
      throw ApiException('Session expirée, reconnectez-vous.');
    }
    if (response.statusCode == 403) {
      throw ApiException("Vous n'êtes pas autorisé à effectuer cette action.");
    }
    if (response.statusCode == 404) {
      throw ApiException('Intervention introuvable.');
    }
    if (response.statusCode == 409) {
      throw ApiException(_detail(_decode(response)) ?? 'Checklist incomplète.');
    }
    if (response.statusCode >= 400) {
      throw ApiException(_detail(_decode(response)) ?? 'Erreur serveur (${response.statusCode}).');
    }
  }
}
