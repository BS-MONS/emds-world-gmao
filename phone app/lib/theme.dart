import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// EMDS World brand palette, matching frontend/src/styles/index.css
/// (--primary: #0891b2, sidebar gradient #0891b2 -> #8b5cf6, status colors).
class AppColors {
  static const primary = Color(0xFF0891B2);
  static const secondary = Color(0xFF8B5CF6);
  static const statusRunning = Color(0xFF10B981);
  static const statusMaintenance = Color(0xFFF59E0B);
  static const statusDown = Color(0xFFEF4444);
  static const statusOut = Color(0xFF64748B);

  static const brandGradient = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [primary, secondary],
  );
}

ThemeData buildAppTheme() {
  final colorScheme = ColorScheme.fromSeed(
    seedColor: AppColors.primary,
    brightness: Brightness.light,
  ).copyWith(secondary: AppColors.secondary);

  // Matches frontend/src/styles/index.css: Outfit for headings/display,
  // Plus Jakarta Sans for body — the same dual-font system as the web app,
  // instead of the platform default (Roboto), which reads as generic/dated.
  final baseTextTheme = GoogleFonts.plusJakartaSansTextTheme();
  final textTheme = baseTextTheme.copyWith(
    displayLarge: GoogleFonts.outfit(textStyle: baseTextTheme.displayLarge, fontWeight: FontWeight.w700),
    displayMedium: GoogleFonts.outfit(textStyle: baseTextTheme.displayMedium, fontWeight: FontWeight.w700),
    headlineLarge: GoogleFonts.outfit(textStyle: baseTextTheme.headlineLarge, fontWeight: FontWeight.w700),
    headlineMedium: GoogleFonts.outfit(textStyle: baseTextTheme.headlineMedium, fontWeight: FontWeight.w700),
    headlineSmall: GoogleFonts.outfit(textStyle: baseTextTheme.headlineSmall, fontWeight: FontWeight.w600),
    titleLarge: GoogleFonts.outfit(textStyle: baseTextTheme.titleLarge, fontWeight: FontWeight.w600),
  );

  return ThemeData(
    useMaterial3: true,
    colorScheme: colorScheme,
    primaryColor: colorScheme.primary,
    scaffoldBackgroundColor: const Color(0xFFF3F6F8),
    textTheme: textTheme,
    appBarTheme: AppBarTheme(
      backgroundColor: colorScheme.primary,
      foregroundColor: Colors.white,
      elevation: 0,
      centerTitle: false,
      titleTextStyle: GoogleFonts.outfit(color: Colors.white, fontSize: 20, fontWeight: FontWeight.w600),
      iconTheme: const IconThemeData(color: Colors.white),
    ),
    cardTheme: CardThemeData(
      elevation: 1,
      margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      clipBehavior: Clip.antiAlias,
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide.none),
      enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide(color: Colors.grey.shade300)),
      focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide(color: colorScheme.primary, width: 2)),
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: colorScheme.primary,
        foregroundColor: Colors.white,
        elevation: 0,
        padding: const EdgeInsets.symmetric(vertical: 16),
        textStyle: GoogleFonts.plusJakartaSans(fontSize: 15, fontWeight: FontWeight.w600),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(foregroundColor: colorScheme.primary),
    ),
    floatingActionButtonTheme: FloatingActionButtonThemeData(
      backgroundColor: colorScheme.primary,
      foregroundColor: Colors.white,
    ),
    navigationBarTheme: NavigationBarThemeData(
      indicatorColor: colorScheme.primary.withOpacity(0.15),
      backgroundColor: Colors.white,
    ),
    chipTheme: ChipThemeData(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
      side: BorderSide.none,
    ),
    listTileTheme: const ListTileThemeData(
      contentPadding: EdgeInsets.symmetric(horizontal: 16, vertical: 4),
    ),
    dividerTheme: DividerThemeData(color: Colors.grey.shade200),
  );
}

/// Semantic color for an equipment/work-order status string, aligned with
/// the web app's status palette (frontend/src/styles/index.css).
Color statusColor(String status) {
  switch (status) {
    case 'En marche':
    case 'Terminée':
    case 'Disponible':
      return AppColors.statusRunning;
    case 'En maintenance':
    case 'En cours':
    case 'Planifiée':
    case 'Assignée':
      return AppColors.statusMaintenance;
    case 'En panne':
      return AppColors.statusDown;
    default:
      return AppColors.statusOut;
  }
}
