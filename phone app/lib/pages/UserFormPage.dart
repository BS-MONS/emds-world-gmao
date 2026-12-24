import 'package:flutter/material.dart';
import 'package:gmao_app/models/admin.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/utils.dart';

/// POST /auth/register (Admin only) — how an Admin provisions a new
/// technician/manager account, since the app itself has no self sign-up.
class UserFormPage extends StatefulWidget {
  const UserFormPage({Key? key}) : super(key: key);

  @override
  State<UserFormPage> createState() => _UserFormPageState();
}

class _UserFormPageState extends State<UserFormPage> {
  final _formKey = GlobalKey<FormState>();
  final _usernameController = TextEditingController();
  final _emailController = TextEditingController();
  final _fullNameController = TextEditingController();
  final _phoneController = TextEditingController();
  final _passwordController = TextEditingController();
  int? _roleId;
  bool _saving = false;
  late Future<List<Role>> _rolesFuture;

  @override
  void initState() {
    super.initState();
    _rolesFuture = Network().getRoles();
  }

  @override
  void dispose() {
    _usernameController.dispose();
    _emailController.dispose();
    _fullNameController.dispose();
    _phoneController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _saving = true);
    try {
      await Network().createUser({
        'username': _usernameController.text.trim(),
        'email': _emailController.text.trim(),
        'full_name': _fullNameController.text.trim(),
        'phone': _phoneController.text.trim().isEmpty ? null : _phoneController.text.trim(),
        'password': _passwordController.text,
        'role_id': _roleId,
      });
      if (!mounted) return;
      Navigator.pop(context, true);
    } catch (e) {
      if (!mounted) return;
      Utils.showSnackBar(context, e.toString());
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Nouvel utilisateur'),
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            TextFormField(
              controller: _usernameController,
              decoration: const InputDecoration(labelText: "Nom d'utilisateur"),
              validator: (v) => (v == null || v.trim().isEmpty) ? 'Champ requis' : null,
            ),
            TextFormField(
              controller: _fullNameController,
              decoration: const InputDecoration(labelText: 'Nom complet'),
              validator: (v) => (v == null || v.trim().isEmpty) ? 'Champ requis' : null,
            ),
            TextFormField(
              controller: _emailController,
              decoration: const InputDecoration(labelText: 'Email'),
              keyboardType: TextInputType.emailAddress,
              validator: (v) => (v == null || v.trim().isEmpty) ? 'Champ requis' : null,
            ),
            TextFormField(controller: _phoneController, decoration: const InputDecoration(labelText: 'Téléphone')),
            TextFormField(
              controller: _passwordController,
              decoration: const InputDecoration(labelText: 'Mot de passe'),
              obscureText: true,
              validator: (v) => (v == null || v.length < 4) ? 'Mot de passe trop court' : null,
            ),
            FutureBuilder<List<Role>>(
              future: _rolesFuture,
              builder: (context, snapshot) {
                final roles = snapshot.data ?? [];
                return DropdownButtonFormField<int>(
                  value: _roleId,
                  decoration: const InputDecoration(labelText: 'Rôle'),
                  items: roles.map((r) => DropdownMenuItem(value: r.id, child: Text(r.name))).toList(),
                  onChanged: (v) => setState(() => _roleId = v),
                  validator: (v) => v == null ? 'Champ requis' : null,
                );
              },
            ),
            const SizedBox(height: 20),
            ElevatedButton(
              style: ElevatedButton.styleFrom(backgroundColor: Colors.blue.shade700),
              onPressed: _saving ? null : _submit,
              child: Padding(
                padding: const EdgeInsets.all(10),
                child: _saving
                    ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2.5))
                    : const Text('Créer le compte'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
