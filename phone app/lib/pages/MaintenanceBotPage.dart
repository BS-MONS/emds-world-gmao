import 'package:flutter/material.dart';
import 'package:gmao_app/models/equipment.dart';
import 'package:gmao_app/models/predictive.dart';
import 'package:gmao_app/pages/EquipmentDetailPage.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/theme.dart';

/// Free-text questions go to a real LLM (backend/app/routers/assistant.py,
/// Groq-hosted, grounded server-side with live fleet/risk data — the API
/// key never touches this client). The "top risk" shortcut and per-machine
/// risk lookups stay deterministic (same data, no LLM round-trip needed).
class _ChatMessage {
  final bool isBot;
  final String text;
  final List<_Choice>? choices;
  final _ViewAction? viewAction;
  final bool topRiskAction;

  _ChatMessage({required this.isBot, required this.text, this.choices, this.viewAction, this.topRiskAction = false});
}

class _Choice {
  final String label;
  final int equipmentId;
  _Choice({required this.label, required this.equipmentId});
}

class _ViewAction {
  final String label;
  final int equipmentId;
  _ViewAction({required this.label, required this.equipmentId});
}

class MaintenanceBotPage extends StatefulWidget {
  const MaintenanceBotPage({Key? key}) : super(key: key);

  @override
  State<MaintenanceBotPage> createState() => _MaintenanceBotPageState();
}

class _MaintenanceBotPageState extends State<MaintenanceBotPage> {
  final List<_ChatMessage> _messages = [];
  final _inputController = TextEditingController();
  final _scrollController = ScrollController();
  List<Equipment> _equipments = [];
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _messages.add(_ChatMessage(
      isBot: true,
      text: "Bonjour ! Posez-moi une question de maintenance, ou voyez directement les machines les plus à risque.",
      topRiskAction: true,
    ));
    Network().getEquipments().then((e) => setState(() => _equipments = e)).catchError((_) {});
  }

  @override
  void dispose() {
    _inputController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(_scrollController.position.maxScrollExtent, duration: const Duration(milliseconds: 250), curve: Curves.easeOut);
      }
    });
  }

  Future<void> _answerForEquipment(Equipment eq) async {
    setState(() => _busy = true);
    try {
      final risk = await Network().getEquipmentRisk(eq.id);
      final lines = <String>["${eq.name} (${eq.code}) :"];
      if (eq.status == 'En panne') {
        lines.add('Cette machine est déjà signalée en panne.');
      } else if (risk.riskScore >= 70) {
        lines.add('Risque de panne élevé (${risk.riskScore.toStringAsFixed(0)}%) — une intervention préventive est recommandée rapidement.');
      } else if (risk.riskScore >= 40) {
        lines.add('Risque modéré (${risk.riskScore.toStringAsFixed(0)}%) — à surveiller de près.');
      } else {
        lines.add('Risque faible (${risk.riskScore.toStringAsFixed(0)}%) pour le moment.');
      }
      lines.add('Fenêtre de prédiction : ${risk.predictionWindowDays} jours.');
      if (risk.topFactors.isNotEmpty) {
        lines.add('Facteurs : ${risk.topFactors.map((f) => f.key).join(', ')}.');
      }
      lines.add(risk.basis == 'ml_model' ? 'Basé sur un modèle entraîné (${risk.trainedOnSamples} échantillons).' : 'Basé sur une heuristique statistique.');

      setState(() {
        _messages.add(_ChatMessage(
          isBot: true,
          text: lines.join(' '),
          viewAction: _ViewAction(label: 'Voir la machine', equipmentId: eq.id),
        ));
      });
    } catch (e) {
      setState(() => _messages.add(_ChatMessage(isBot: true, text: "Désolé, je n'ai pas pu récupérer ces informations.")));
    } finally {
      setState(() => _busy = false);
      _scrollToBottom();
    }
  }

  Future<void> _showTopRisk() async {
    setState(() => _busy = true);
    try {
      final ranked = await Network().getAtRiskEquipment(limit: 5);
      setState(() {
        _messages.add(_ChatMessage(
          isBot: true,
          text: 'Voici les machines les plus à risque en ce moment :',
          choices: ranked
              .map((item) => _Choice(
                    label: '${item.equipmentName} (${item.equipmentCode}) — ${item.riskScore.toStringAsFixed(0)}% ${item.riskLevel}',
                    equipmentId: item.equipmentId,
                  ))
              .toList(),
        ));
      });
    } catch (e) {
      setState(() => _messages.add(_ChatMessage(isBot: true, text: "Désolé, je n'ai pas pu récupérer ce classement.")));
    } finally {
      setState(() => _busy = false);
      _scrollToBottom();
    }
  }

  Future<void> _handleChoice(int equipmentId) async {
    final eq = _equipments.where((e) => e.id == equipmentId).cast<Equipment?>().firstWhere((e) => e != null, orElse: () => null);
    if (eq != null) await _answerForEquipment(eq);
  }

  List<Map<String, String>> _historyForApi() {
    // Only plain back-and-forth turns make sense as LLM context; skip
    // action-only bubbles (choice lists, view-machine buttons) whose text
    // alone wouldn't read naturally as conversation history.
    return _messages
        .where((m) => m.choices == null && m.viewAction == null && !m.topRiskAction)
        .map((m) => {'role': m.isBot ? 'assistant' : 'user', 'content': m.text})
        .toList();
  }

  Future<void> _handleSend() async {
    final query = _inputController.text.trim();
    if (query.isEmpty || _busy) return;
    _inputController.clear();
    final history = _historyForApi();
    setState(() {
      _messages.add(_ChatMessage(isBot: false, text: query));
      _busy = true;
    });
    _scrollToBottom();

    try {
      final reply = await Network().sendAssistantMessage(query, history);
      setState(() => _messages.add(_ChatMessage(isBot: true, text: reply)));
    } catch (e) {
      setState(() => _messages.add(_ChatMessage(isBot: true, text: e.toString())));
    } finally {
      setState(() => _busy = false);
      _scrollToBottom();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Assistant maintenance')),
      body: Column(
        children: [
          Expanded(
            child: ListView.builder(
              controller: _scrollController,
              padding: const EdgeInsets.all(12),
              itemCount: _messages.length + (_busy ? 1 : 0),
              itemBuilder: (context, index) {
                if (index == _messages.length) {
                  return _bubble(isBot: true, child: const Text('Un instant…'));
                }
                final m = _messages[index];
                return _bubble(
                  isBot: m.isBot,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(m.text, style: TextStyle(color: m.isBot ? Colors.black87 : Colors.white)),
                      if (m.choices != null) ...[
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 6,
                          runSpacing: 6,
                          children: m.choices!
                              .map((c) => ActionChip(label: Text(c.label, style: const TextStyle(fontSize: 12)), onPressed: _busy ? null : () => _handleChoice(c.equipmentId)))
                              .toList(),
                        ),
                      ],
                      if (m.viewAction != null) ...[
                        const SizedBox(height: 8),
                        TextButton(
                          onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => EquipmentDetailPage(equipmentId: m.viewAction!.equipmentId))),
                          child: Text(m.viewAction!.label),
                        ),
                      ],
                      if (m.topRiskAction) ...[
                        const SizedBox(height: 8),
                        TextButton(onPressed: _busy ? null : _showTopRisk, child: const Text('Voir les machines à risque')),
                      ],
                    ],
                  ),
                );
              },
            ),
          ),
          SafeArea(
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _inputController,
                      enabled: !_busy,
                      decoration: const InputDecoration(hintText: 'Posez votre question…'),
                      onSubmitted: (_) => _handleSend(),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton.filled(
                    onPressed: _busy ? null : _handleSend,
                    icon: const Icon(Icons.send),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _bubble({required bool isBot, required Widget child}) {
    return Align(
      alignment: isBot ? Alignment.centerLeft : Alignment.centerRight,
      child: Container(
        constraints: const BoxConstraints(maxWidth: 320),
        margin: const EdgeInsets.symmetric(vertical: 4),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: isBot ? Colors.white : AppColors.primary,
          borderRadius: BorderRadius.circular(14),
          boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.05), blurRadius: 4, offset: const Offset(0, 2))],
        ),
        child: child,
      ),
    );
  }
}
