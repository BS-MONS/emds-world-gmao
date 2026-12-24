import 'package:flutter/material.dart';
import 'package:gmao_app/models/admin.dart';
import 'package:gmao_app/services/api.dart';
import 'package:intl/intl.dart';

/// GET /admin/audit-logs (Admin only).
class AuditLogsPage extends StatefulWidget {
  const AuditLogsPage({Key? key}) : super(key: key);

  @override
  State<AuditLogsPage> createState() => _AuditLogsPageState();
}

class _AuditLogsPageState extends State<AuditLogsPage> {
  late Future<List<AuditLogEntry>> _future;

  @override
  void initState() {
    super.initState();
    _future = Network().getAuditLogs(limit: 200);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Journal d'audit"),
      ),
      body: FutureBuilder<List<AuditLogEntry>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return Center(child: Text('${snapshot.error}', style: const TextStyle(color: Colors.red)));
          }
          final logs = snapshot.data ?? [];
          if (logs.isEmpty) return const Center(child: Text('Aucune entrée.'));
          return ListView.separated(
            itemCount: logs.length,
            separatorBuilder: (_, __) => const Divider(height: 1),
            itemBuilder: (context, index) {
              final log = logs[index];
              return ListTile(
                dense: true,
                leading: const Icon(Icons.history, size: 20),
                title: Text(log.action),
                subtitle: Text(
                  [
                    if (log.username != null) log.username!,
                    if (log.targetType != null) '${log.targetType}${log.targetId != null ? ' #${log.targetId}' : ''}',
                  ].join(' · '),
                ),
                trailing: Text(DateFormat('dd/MM HH:mm').format(log.timestamp), style: const TextStyle(fontSize: 11)),
              );
            },
          );
        },
      ),
    );
  }
}
