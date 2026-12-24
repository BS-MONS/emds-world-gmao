import 'dart:async';

import 'package:flutter/material.dart';
import 'package:gmao_app/pages/DashboardPage.dart';
import 'package:gmao_app/pages/gestionInterventionPage.dart';
import 'package:gmao_app/pages/loginPage.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/theme.dart';
import 'package:intl/date_symbol_data_local.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await initializeDateFormatting('fr_FR', null);
  runApp(MyApp());
}

class MyApp extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'EMDS World',
      theme: buildAppTheme(),
      home: HomePage(),
      // This is a phone app: on an actual phone the screen is already
      // narrower than 480px, so this is a no-op there. On web/desktop
      // (a wide browser window), it keeps every screen phone-shaped
      // instead of stretching grids/cards across the whole window.
      builder: (context, child) {
        final width = MediaQuery.of(context).size.width;
        if (width <= 480 || child == null) return child ?? const SizedBox.shrink();
        return ColoredBox(
          color: const Color(0xFFE2E8F0),
          child: Center(
            child: Container(
              width: 430,
              margin: const EdgeInsets.symmetric(vertical: 24),
              clipBehavior: Clip.antiAlias,
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(28),
                boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.25), blurRadius: 40, offset: const Offset(0, 12))],
              ),
              child: child,
            ),
          ),
        );
      },
    );
  }
}

class HomePage extends StatefulWidget {
  @override
  _HomePageState createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {

  bool _isVisible = false;

  @override
  void initState() {
    super.initState();

    Timer(const Duration(milliseconds: 1500), () async {
      final loggedIn = await Network().isLoggedIn();
      Widget destination = LoginPage();
      if (loggedIn) {
        final role = await Network().currentRole();
        final isAdminOrManager = role == 'Admin' || role == 'Responsable Maintenance';
        destination = isAdminOrManager ? DashboardPage() : ManageInterventions();
      }
      if (!mounted) return;
      Navigator.of(context).pushAndRemoveUntil(
          MaterialPageRoute(builder: (context) => destination), (route) => false);
    });

    Timer(const Duration(milliseconds: 10), () {
      if (!mounted) return;
      setState(() {
        _isVisible = true; // Now it is showing fade effect and navigating to Login page
      });
    });
  }

  @override
  Widget build(BuildContext context) {

    return Container(
      decoration: const BoxDecoration(gradient: AppColors.brandGradient),
      child: AnimatedOpacity(
        opacity: _isVisible ? 1.0 : 0,
        duration: Duration(milliseconds: 1200),
        child: Center(
          child: AnimatedScale(
            scale: _isVisible ? 1.0 : 0.6,
            duration: const Duration(milliseconds: 900),
            curve: Curves.easeOutBack,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Container(
                  width: 220,
                  padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
                  decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(24),
                      color: Colors.white,
                      boxShadow: [
                        BoxShadow(
                          color: Colors.black.withOpacity(0.2),
                          blurRadius: 16.0,
                          offset: const Offset(0, 6),
                        )
                      ]
                  ),
                  child: Image.asset("assets/images/logo.png", fit: BoxFit.contain),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
