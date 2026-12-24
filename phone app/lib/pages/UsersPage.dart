import 'package:flutter/material.dart';
import 'package:gmao_app/theme.dart';
import 'package:gmao_app/models/admin.dart';
import 'package:gmao_app/pages/UserFormPage.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/utils.dart';

/// GET /admin/users (Admin/Manager). Creating/deactivating accounts is
/// Admin-only (backend/app/routers/admin.py, backend/app/routers/auth.py).
class UsersPage extends StatefulWidget {
  const UsersPage({Key? key}) : super(key: key);

  @override
  State<UsersPage> createState() => _UsersPageState();
}

class _UsersPageState extends State<UsersPage> {
  late Future<List<AppUser>> _future;
  String? _role;

  @override
  void initState() {
    super.initState();
    _future = Network().getUsers();
    Network().currentRole().then((r) => setState(() => _role = r));
  }

  bool get _isAdmin => _role == 'Admin';

  void _reload() {
    final future = Network().getUsers();
    setState(() { _future = future; });
  }

  Future<void> _toggleActive(AppUser user) async {
    try {
      await Network().updateUser(user.id, {'is_active': !user.isActive});
      _reload();
    } catch (e) {
      if (!mounted) return;
      Utils.showSnackBar(context, e.toString());
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Utilisateurs'),
      ),
      floatingActionButton: _isAdmin
          ? FloatingActionButton(
              child: const Icon(Icons.person_add),
              onPressed: () async {
                final created = await Navigator.push(context, MaterialPageRoute(builder: (_) => UserFormPage()));
                if (created == true) _reload();
              },
            )
          : null,
      body: FutureBuilder<List<AppUser>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return Center(child: Text('${snapshot.error}', style: const TextStyle(color: Colors.red)));
          }
          final users = snapshot.data ?? [];
          return ListView.builder(
            padding: const EdgeInsets.only(top: 4, bottom: 12),
            itemCount: users.length,
            itemBuilder: (context, index) {
              final u = users[index];
              return Card(
                child: ListTile(
                  leading: CircleAvatar(
                    backgroundColor: u.isActive ? AppColors.primary.withOpacity(0.12) : Colors.grey.shade200,
                    child: Icon(Icons.person, color: u.isActive ? AppColors.primary : Colors.grey),
                  ),
                  title: Text(u.fullName),
                  subtitle: Text('${u.username} · ${u.role?.name ?? '—'}'),
                  trailing: _isAdmin
                      ? Switch(
                          value: u.isActive,
                          onChanged: (_) => _toggleActive(u),
                        )
                      : Text(u.isActive ? 'Actif' : 'Inactif', style: TextStyle(color: u.isActive ? AppColors.statusRunning : Colors.grey)),
                ),
              );
            },
          );
        },
      ),
    );
  }
}
