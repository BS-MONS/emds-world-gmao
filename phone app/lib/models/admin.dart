/// Mirrors backend/app/schemas/schemas.py: Role, User, AuditLog.
class Role {
  final int id;
  final String name;
  final String? permissions;
  Role({required this.id, required this.name, this.permissions});
  factory Role.fromJson(Map<String, dynamic> json) =>
      Role(id: json['id'] as int, name: (json['name'] ?? '') as String, permissions: json['permissions'] as String?);
}

class AppUser {
  final int id;
  final String username;
  final String email;
  final String? phone;
  final String fullName;
  final bool isActive;
  final Role? role;

  AppUser({
    required this.id,
    required this.username,
    required this.email,
    this.phone,
    required this.fullName,
    required this.isActive,
    this.role,
  });

  factory AppUser.fromJson(Map<String, dynamic> json) => AppUser(
        id: json['id'] as int,
        username: (json['username'] ?? '') as String,
        email: (json['email'] ?? '') as String,
        phone: json['phone'] as String?,
        fullName: (json['full_name'] ?? '') as String,
        isActive: (json['is_active'] ?? true) as bool,
        role: json['role'] != null ? Role.fromJson(json['role'] as Map<String, dynamic>) : null,
      );
}

class AuditLogEntry {
  final int id;
  final int? userId;
  final String? username;
  final String action;
  final String? targetType;
  final int? targetId;
  final DateTime timestamp;

  AuditLogEntry({
    required this.id,
    this.userId,
    this.username,
    required this.action,
    this.targetType,
    this.targetId,
    required this.timestamp,
  });

  factory AuditLogEntry.fromJson(Map<String, dynamic> json) => AuditLogEntry(
        id: json['id'] as int,
        userId: json['user_id'] as int?,
        username: json['user'] != null ? (json['user']['username'] as String?) : null,
        action: (json['action'] ?? '') as String,
        targetType: json['target_type'] as String?,
        targetId: json['target_id'] as int?,
        timestamp: DateTime.parse(json['timestamp'] as String),
      );
}
